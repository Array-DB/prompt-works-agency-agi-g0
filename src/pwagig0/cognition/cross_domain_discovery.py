"""M11: bounded cross-domain research discovery on pinned official ARC tasks.

Sequence reversal is discovered using the existing M9 DSL and replayed from
an M10 snapshot. Its two verified grid-axis lifts prioritize, but never expand,
a common grid candidate space. ARC train pairs are visible to search; original
test outputs are kept outside the TrainingView and used only for scoring.
This is data-only local research, not a general ARC solver or tool authority.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from hashlib import sha1, sha256
from itertools import product
import json
from pathlib import Path
import platform
import re

from .configuration import _digest
from .skill_first import (
    Budget, Goal, Meter, Recipe, ReviewApproval, SkillCandidate, VerifiedSkillLibrary,
    OPERATIONS, audit_candidate, digest, execute_recipe,
)
from .skill_snapshots import SkillSnapshotStore

ARC_MANIFEST_SHA256 = "67c08c4f9ccee985123fb35455a830c00e1bf344f1581ef52731bd59d2e68030"
ARC_COMMIT = "399030444e0ab0cc8b4e199870fb20b863846f34"
CANDIDATE_CEILING = 48
MAX_WORK = 2_000_000
SEED = 369
Grid = tuple[tuple[int, ...], ...]


def _grid(value: Grid) -> None:
    if (type(value) is not tuple or not 1 <= len(value) <= 30
            or type(value[0]) is not tuple or not 1 <= len(value[0]) <= 30
            or any(type(row) is not tuple or len(row) != len(value[0])
                   or any(type(c) is not int or not 0 <= c <= 9 for c in row) for row in value)):
        raise ValueError("Expected immutable ARC grid of 1–30 rows and columns, colors 0–9")


def _cells(grid: Grid) -> int:
    return len(grid) * len(grid[0])


@dataclass(frozen=True)
class ArcPair:
    inputs: Grid
    outputs: Grid

    def __post_init__(self) -> None:
        _grid(self.inputs)
        _grid(self.outputs)


@dataclass(frozen=True)
class TrainingView:
    task_id: str
    demonstrations: tuple[ArcPair, ...]
    queries: tuple[Grid, ...]

    def __post_init__(self) -> None:
        if (type(self.task_id) is not str or not re.fullmatch(r"[a-z0-9-]{1,80}", self.task_id)
                or type(self.demonstrations) is not tuple or not 1 <= len(self.demonstrations) <= 16
                or any(type(p) is not ArcPair for p in self.demonstrations)
                or type(self.queries) is not tuple or not 1 <= len(self.queries) <= 16):
            raise ValueError("Invalid training-only task")
        for grid in self.queries:
            _grid(grid)


@dataclass(frozen=True)
class ArcTask:
    split: str
    view: TrainingView
    answers: tuple[Grid, ...]

    def __post_init__(self) -> None:
        if (self.split not in ("exploratory", "locked") or type(self.view) is not TrainingView
                or type(self.answers) is not tuple or len(self.answers) != len(self.view.queries)):
            raise ValueError("Invalid held-out output set")
        for grid in self.answers:
            _grid(grid)


@dataclass(frozen=True)
class ArcSubset:
    manifest_digest: str
    commit: str
    exploratory: tuple[ArcTask, ...]
    locked: tuple[ArcTask, ...]

    def __post_init__(self) -> None:
        _digest(self.manifest_digest)
        if (self.commit != ARC_COMMIT or type(self.exploratory) is not tuple
                or type(self.locked) is not tuple or len(self.exploratory) != 12 or len(self.locked) != 36
                or any(type(t) is not ArcTask or t.split != "exploratory" for t in self.exploratory)
                or any(type(t) is not ArcTask or t.split != "locked" for t in self.locked)
                or len({t.view.task_id for t in self.exploratory + self.locked}) != 48):
            raise ValueError("Fixed 12/36 distinct ARC subset required")


def _json(raw: bytes) -> object:
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError("Duplicate JSON key")
            obj[k] = v
        return obj
    return json.loads(raw, object_pairs_hook=unique)


def _read(path: Path, limit: int) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular pinned source file")
    with path.open("rb") as file:
        raw = file.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Pinned file size ceiling")
    return raw


def _parse_pair(obj: object) -> ArcPair:
    if type(obj) is not dict or set(obj) != {"input", "output"}:
        raise ValueError("Invalid ARC pair")
    for x in obj.values():
        if type(x) is not list or any(type(row) is not list for row in x):
            raise ValueError("Invalid ARC grid array")
    return ArcPair(tuple(tuple(row) for row in obj["input"]), tuple(tuple(row) for row in obj["output"]))


def load_arc_subset(root: str | Path, expected_digest: str) -> ArcSubset:
    """Verify source manifest, original bytes and historical Git blob IDs."""
    _digest(expected_digest)
    root = Path(root)
    manifest_raw = _read(root / "manifest.json", 128 * 1024)
    if sha256(manifest_raw).hexdigest() != expected_digest:
        raise ValueError("ARC subset manifest SHA-256 mismatch")
    try:
        manifest = _json(manifest_raw)
        if (type(manifest) is not dict or set(manifest) != {"schema", "source", "commit", "tree", "license", "selection", "entries"}
                or manifest["schema"] != "tcna-m11-arc-subset@1"
                or manifest["source"] != "https://github.com/fchollet/ARC-AGI"
                or manifest["commit"] != ARC_COMMIT or manifest["license"] != "Apache-2.0"
                or type(manifest["entries"]) is not list or len(manifest["entries"]) != 49):
            raise ValueError("Invalid pinned ARC manifest")
        tasks = {"exploratory": [], "locked": []}
        seen = set()
        for entry in manifest["entries"]:
            if (type(entry) is not dict or set(entry) != {"path", "bytes", "git_blob_sha", "sha256"}
                    or type(entry["path"]) is not str or entry["path"] in seen
                    or type(entry["bytes"]) is not int or not 0 < entry["bytes"] <= 100_000):
                raise ValueError("Invalid manifest entry")
            path = entry["path"]
            seen.add(path)
            match = re.fullmatch(r"data/(training|evaluation)/([0-9a-f]{8})\.json", path)
            if path != "LICENSE" and match is None:
                raise ValueError("Only declared ARC JSON and license paths")
            _digest(entry["sha256"])
            raw = _read(root / path, 100_000)
            blob = sha1(f"blob {len(raw)}\0".encode() + raw, usedforsecurity=False).hexdigest()
            if len(raw) != entry["bytes"] or sha256(raw).hexdigest() != entry["sha256"] or blob != entry["git_blob_sha"]:
                raise ValueError("ARC source blob mismatch")
            if path == "LICENSE":
                continue
            obj = _json(raw)
            if (type(obj) is not dict or set(obj) not in ({"train", "test"}, {"train", "test", "name"})
                    or ("name" in obj and type(obj["name"]) is not str)):
                raise ValueError("Invalid ARC task")
            # Original ARC optionally includes a human-readable name. Ignore
            # it entirely; only demonstration pairs guide discovery.
            if any(type(obj[key]) is not list or not 1 <= len(obj[key]) <= 16 for key in ("train", "test")):
                raise ValueError("Invalid ARC task pair count")
            train = tuple(_parse_pair(p) for p in obj["train"])
            test = tuple(_parse_pair(p) for p in obj["test"])
            split = "exploratory" if match[1] == "training" else "locked"
            # Test outputs never enter this training/search contract.
            view = TrainingView(match[2], train, tuple(p.inputs for p in test))
            tasks[split].append(ArcTask(split, view, tuple(p.outputs for p in test)))
        if "LICENSE" not in seen:
            raise ValueError("Upstream license required")
        return ArcSubset(expected_digest, manifest["commit"],
                         tuple(tasks["exploratory"]), tuple(tasks["locked"]))
    except (ValueError, KeyError, TypeError, RecursionError, UnicodeError) as exc:
        raise ValueError("Invalid or corrupted ARC source subset") from exc


class GridOp(str, Enum):
    FLIP_X = "flip-x"
    FLIP_Y = "flip-y"
    TRANSPOSE = "transpose"
    CROP = "crop-nonzero"
    REPEAT_X = "repeat-x"
    REPEAT_Y = "repeat-y"
    STRETCH_X = "stretch-x"
    STRETCH_Y = "stretch-y"
    MASK = "nonzero-mask"


class CandidateRejected(ValueError):
    """A bounded candidate cannot implement this case."""


class GridBudgetExceeded(ValueError):
    pass


class GridMeter:
    """Modeled cell visits/writes, not physical compute or measured latency."""
    def __init__(self, max_work: int = MAX_WORK, *, initial: int = 0):
        if (type(max_work) is not int or not 1 <= max_work <= MAX_WORK
                or type(initial) is not int or not 0 <= initial <= max_work):
            raise ValueError("Invalid grid work budget")
        self.max_work, self.work = max_work, initial

    def charge(self, units: int) -> None:
        if type(units) is not int or units < 0:
            raise ValueError("Invalid work charge")
        if self.work + units > self.max_work:
            raise GridBudgetExceeded("Grid work ceiling")
        self.work += units


def transform(grid: Grid, op: GridOp, meter: GridMeter) -> Grid:
    _grid(grid)
    if type(op) is not GridOp or type(meter) is not GridMeter:
        raise ValueError("Typed grid operation and meter required")
    h, w = len(grid), len(grid[0])
    meter.charge(h * w)
    if ((op in (GridOp.REPEAT_X, GridOp.STRETCH_X) and w > 15)
            or (op in (GridOp.REPEAT_Y, GridOp.STRETCH_Y) and h > 15)):
        raise CandidateRejected("Output grid dimension ceiling")
    if op is GridOp.CROP:
        nonzero = [(y, x) for y, row in enumerate(grid) for x, color in enumerate(row) if color]
        if not nonzero:
            raise CandidateRejected("Empty nonzero bounding box")
        ys, xs = zip(*nonzero)
        y0, y1, x0, x1 = min(ys), max(ys)+1, min(xs), max(xs)+1
        meter.charge((y1-y0)*(x1-x0))
        return tuple(row[x0:x1] for row in grid[y0:y1])
    meter.charge(h*w*(2 if op in (GridOp.REPEAT_X, GridOp.REPEAT_Y,
                                   GridOp.STRETCH_X, GridOp.STRETCH_Y) else 1))
    if op is GridOp.FLIP_X:
        return tuple(row[::-1] for row in grid)
    if op is GridOp.FLIP_Y:
        return grid[::-1]
    if op is GridOp.TRANSPOSE:
        return tuple(tuple(col) for col in zip(*grid))
    if op is GridOp.REPEAT_X:
        return tuple(row + row for row in grid)
    if op is GridOp.REPEAT_Y:
        return grid + grid
    if op is GridOp.STRETCH_X:
        return tuple(tuple(color for c in row for color in (c, c)) for row in grid)
    if op is GridOp.STRETCH_Y:
        return tuple(row for r in grid for row in (r, r))
    return tuple(tuple(int(bool(c)) for c in row) for row in grid)


@dataclass(frozen=True)
class GridPlan:
    ops: tuple[GridOp, ...]
    palette: tuple[tuple[int, int], ...]

    def __post_init__(self) -> None:
        if (type(self.ops) is not tuple or len(self.ops) > 2
                or any(type(op) is not GridOp for op in self.ops)
                or type(self.palette) is not tuple or len(self.palette) > 10
                or any(type(pair) is not tuple or len(pair) != 2 or any(type(c) is not int or not 0 <= c <= 9 for c in pair)
                       for pair in self.palette)
                or tuple(sorted(self.palette)) != self.palette
                or len({p[0] for p in self.palette}) != len(self.palette)):
            raise ValueError("Invalid bounded grid DSL")


def execute_plan(plan: GridPlan, grid: Grid, meter: GridMeter) -> Grid:
    if type(plan) is not GridPlan:
        raise ValueError("Typed data-only grid plan required")
    _grid(grid)
    for op in plan.ops:
        grid = transform(grid, op, meter)
    meter.charge(_cells(grid))
    if not plan.palette:
        return grid
    palette = dict(plan.palette)
    if any(c not in palette for row in grid for c in row):
        raise CandidateRejected("Unseen color in nonidentity learned palette")
    return tuple(tuple(palette[c] for c in row) for row in grid)


def _fit(ops: tuple[GridOp, ...], view: TrainingView, meter: GridMeter) -> GridPlan:
    mapping: dict[int, int] = {}
    for pair in view.demonstrations:
        grid = pair.inputs
        for op in ops:
            grid = transform(grid, op, meter)
        meter.charge(_cells(grid))
        target = pair.outputs
        if len(grid) != len(target) or len(grid[0]) != len(target[0]):
            raise CandidateRejected("Incompatible shape")
        for row, expected in zip(grid, target):
            for source, dest in zip(row, expected):
                if source in mapping and mapping[source] != dest:
                    raise CandidateRejected("Conflicting pointwise palette")
                mapping[source] = dest
    palette = tuple(sorted(mapping.items())) if any(k != v for k, v in mapping.items()) else ()
    plan = GridPlan(ops, palette)
    # Independent upstream labels verify every demonstration after fitting.
    for pair in view.demonstrations:
        if execute_plan(plan, pair.inputs, meter) != pair.outputs:
            raise CandidateRejected("Demonstration verification failed")
    return plan


# Source demonstration labels written explicitly, disjoint from M9 audit banks.
_SOURCE = (
    (("iris", "oak", "iris", ""), ("", "iris", "oak", "iris")),
    ((" Sun ", "MOON", "star"), ("star", "MOON", " Sun ")),
    (("3", "12", "2", "12"), ("12", "2", "12", "3")),
)


@dataclass(frozen=True)
class SourceEvidence:
    snapshot_pin: str
    candidate_digest: str
    record_digest: str
    demo_digest: str
    candidate_attempts: int
    modeled_source_work: int


def discover_source(store: SkillSnapshotStore, source_pin: str | None = None) -> SourceEvidence:
    """Discover a known typed reversal from explicit sequence demonstrations.

    One-step enumeration, independent M9 audit/approval replay, sealed M10
    snapshot. Reproduce the discovery evidence even when using a retained pin.
    The review is a declared local fixture review, not authentication.
    """
    if type(store) is not SkillSnapshotStore:
        raise ValueError("Explicit snapshot store required")
    meter = Meter(Budget(max_work=100000))
    chosen = None
    attempts = 0
    for op in sorted(OPERATIONS):
        attempts += 1
        recipe = Recipe((op,))
        if all(execute_recipe(recipe, values, meter) == expected for values, expected in _SOURCE):
            chosen = SkillCandidate(Goal.REVERSE, recipe, ("reverse", "sequence"))
            break
    if chosen is None:
        raise ValueError("Source discovery failed")
    audit = audit_candidate(chosen, meter)
    library = VerifiedSkillLibrary()
    record = library.admit(chosen, audit, ReviewApproval(chosen.digest, audit.digest, "m11-fixture-review"), meter)
    library.freeze()
    pin = store.save(library) if source_pin is None else source_pin
    replayed = store.load(pin)
    if replayed.records != library.records or replayed.digest != library.digest:
        raise ValueError("Pinned source snapshot does not match discovered skill")
    return SourceEvidence(pin, chosen.digest, record.digest, digest(_SOURCE), attempts, meter.total_work)


@dataclass(frozen=True)
class TransferProof:
    source_pin: str
    record_digest: str
    target_ops: tuple[GridOp, ...]
    compatibility_digest: str
    modeled_target_work: int
    modeled_source_lane_work: int

    def __post_init__(self) -> None:
        for value in (self.source_pin, self.record_digest, self.compatibility_digest):
            _digest(value)
        if (self.target_ops != (GridOp.FLIP_X, GridOp.FLIP_Y)
                or type(self.modeled_target_work) is not int or self.modeled_target_work < 1
                or type(self.modeled_source_lane_work) is not int or self.modeled_source_lane_work < 1):
            raise ValueError("Invalid axis compatibility proof")


def establish_transfer(library: VerifiedSkillLibrary, source_pin: str) -> TransferProof:
    """Verify two axis lifts on independently specified target challenges."""
    _digest(source_pin)
    if (type(library) is not VerifiedSkillLibrary or not library.sealed or len(library.records) != 1
            or library.records[0].candidate.goal is not Goal.REVERSE
            or library.records[0].candidate.recipe != Recipe(("reverse",))):
        raise ValueError("Replayed sealed reversal skill required")
    record = library.records[0]
    challenges = (
        (((1, 2, 0), (3, 0, 4)), ((0, 2, 1), (4, 0, 3)), ((3, 0, 4), (1, 2, 0))),
        (((9, 8), (0, 7), (6, 5)), ((8, 9), (7, 0), (5, 6)), ((6, 5), (0, 7), (9, 8))),
    )
    meter = GridMeter()
    source_meter = Meter(Budget())
    for grid, flip_x, flip_y in challenges:
        for op, expected in ((GridOp.FLIP_X, flip_x), (GridOp.FLIP_Y, flip_y)):
            lanes = grid if op is GridOp.FLIP_X else tuple(tuple(col) for col in zip(*grid))
            reversed_lanes = tuple(tuple(int(c) for c in execute_recipe(
                record.candidate.recipe, tuple(str(c) for c in lane), source_meter)) for lane in lanes)
            lifted = reversed_lanes if op is GridOp.FLIP_X else tuple(tuple(row) for row in zip(*reversed_lanes))
            if lifted != expected or transform(grid, op, meter) != expected:
                raise ValueError("Target compatibility challenge failed")
    proof_digest = digest({"source_pin": source_pin, "record": record.digest,
                           "challenges": challenges, "maps": ["horizontal-lanes", "vertical-lanes"],
                           "source_lane_work": source_meter.total_work})
    return TransferProof(source_pin, record.digest, (GridOp.FLIP_X, GridOp.FLIP_Y), proof_digest, meter.work, source_meter.total_work)


def candidate_order(mode: str, task_id: str, *, proof: TransferProof | None = None) -> tuple[tuple[GridOp, ...], ...]:
    """Common 1 + 9 + 81 structural candidates; only the ordering differs."""
    if (mode not in ("cold", "random", "transfer")
            or (mode == "transfer" and type(proof) is not TransferProof)
            or (mode != "transfer" and proof is not None)):
        raise ValueError("Explicit ordering and checked transfer proof required")
    ops = tuple(sorted(GridOp, key=lambda x: x.value))
    all_plans = tuple(p for depth in (0, 1, 2) for p in product(ops, repeat=depth))
    # Cold uses the unprivileged lexicographic order, independent of the
    # source prior. Each comparator preserves depth-first complexity.
    if mode == "transfer":
        return tuple(sorted(all_plans, key=lambda p: (len(p), -sum(op in proof.target_ops for op in p),
                                                      tuple(o.value for o in p))))
    if mode == "random":
        return tuple(sorted(all_plans, key=lambda p: (len(p), digest([SEED, task_id, p]))))
    return all_plans


@dataclass(frozen=True)
class SearchResult:
    plan: GridPlan | None
    attempts: int
    work: int
    status: str
    training_digest: str


def search(view: TrainingView, order: tuple[tuple[GridOp, ...], ...], *,
           ceiling: int = CANDIDATE_CEILING, max_work: int = MAX_WORK) -> SearchResult:
    if (type(view) is not TrainingView or type(ceiling) is not int or not 1 <= ceiling <= 91
            or type(order) is not tuple or not 1 <= len(order) <= 91):
        raise ValueError("Bounded typed search required")
    for ops in order:
        GridPlan(ops, ())
    if len(set(order)) != len(order):
        raise ValueError("Repeated candidate")
    meter = GridMeter(max_work)
    attempts = 0
    training_digest = digest([view.task_id, [asdict(p) for p in view.demonstrations]])
    for ops in order[:ceiling]:
        attempts += 1
        try:
            plan = _fit(ops, view, meter)
        except CandidateRejected:
            continue
        except GridBudgetExceeded:
            return SearchResult(None, attempts, meter.work, "work-ceiling", training_digest)
        return SearchResult(plan, attempts, meter.work, "train-fit", training_digest)
    return SearchResult(None, attempts, meter.work, "no-train-fit", training_digest)


def _episode(task: ArcTask, order: tuple[tuple[GridOp, ...], ...], ceiling: int) -> dict:
    result = search(task.view, order, ceiling=ceiling)
    meter = GridMeter(initial=result.work)
    predictions: list[Grid | None] = []
    failures = 0
    if result.plan is not None:
        for query in task.view.queries:
            try:
                predictions.append(execute_plan(result.plan, query, meter))
            except (CandidateRejected, GridBudgetExceeded):
                predictions.append(None)
                failures += 1
    else:
        predictions = [None] * len(task.view.queries)
    # The complete prediction vector is fixed before accessing held-out output.
    exact = [p == a for p, a in zip(predictions, task.answers)]
    return {"task_id": task.view.task_id, "split": task.split,
            "training_digest": result.training_digest, "status": result.status,
            "candidate_attempts": result.attempts, "work": meter.work,
            "plan": asdict(result.plan) if result.plan is not None else None,
            "test_pairs": len(exact), "correct_test_pairs": sum(exact),
            "solved": all(exact), "abstained": result.plan is None, "execution_failures": failures,
            "prediction_digests": [digest(p) if p is not None else None for p in predictions],
            "gold_digests": [digest(a) for a in task.answers],
            "contains_lifted_axis": result.plan is not None and any(op in (GridOp.FLIP_X, GridOp.FLIP_Y) for op in result.plan.ops)}


def _metrics(rows: list[dict]) -> dict:
    n = len(rows)
    tests = sum(r["test_pairs"] for r in rows)
    solved = sum(r["solved"] for r in rows)
    return {"tasks": n, "test_pairs": tests, "solved": solved, "task_accuracy": solved/n,
            "correct_test_pairs": sum(r["correct_test_pairs"] for r in rows),
            "train_fit": sum(r["plan"] is not None for r in rows),
            "abstained": sum(r["abstained"] for r in rows),
            "execution_failures": sum(r["execution_failures"] for r in rows),
            "candidate_attempts": sum(r["candidate_attempts"] for r in rows),
            "modeled_work": sum(r["work"] for r in rows),
            "solved_with_axis": sum(r["solved"] and r["contains_lifted_axis"] for r in rows)}


def _local_probe(proof: TransferProof) -> dict:
    """Exploratory post-benchmark mechanism check, not external evidence."""
    view = TrainingView("local-axis-probe", (
        ArcPair(((1, 2, 1), (3, 4, 5)), ((1, 2, 1), (5, 4, 3))),
        ArcPair(((4, 4, 5), (1, 3, 4)), ((5, 4, 4), (4, 3, 1))),
    ), (((8, 1), (2, 3)),))
    # The explicitly set output is withheld from search in both arms.
    target = ArcTask("exploratory", view, (((1, 8), (3, 2)),))
    return {name: _episode(target, candidate_order(name, view.task_id,
                         proof=proof if name == "transfer" else None), CANDIDATE_CEILING)
            for name in ("cold", "transfer")}


def run_benchmark(suite: ArcSubset, snapshot_directory: str | Path, *, source_pin: str | None = None) -> dict:
    if type(suite) is not ArcSubset:
        raise ValueError("Pinned ARC subset required")
    store = SkillSnapshotStore(snapshot_directory)
    source = discover_source(store, source_pin)
    proof = establish_transfer(store.load(source.snapshot_pin), source.snapshot_pin)
    arms = {}
    for name in ("direct-palette", "cold-search", "random-search", "transfer-search", "exhaustive-control"):
        rows = []
        ceiling = 1 if name == "direct-palette" else 91 if name == "exhaustive-control" else CANDIDATE_CEILING
        for task in suite.exploratory + suite.locked:
            mode = "transfer" if name == "transfer-search" else "random" if name == "random-search" else "cold"
            order = candidate_order(mode, task.view.task_id, proof=proof if mode == "transfer" else None)
            rows.append(_episode(task, order, ceiling))
        arms[name] = {"candidate_ceiling": ceiling, "episodes": rows,
                      "metrics": {split: _metrics([r for r in rows if r["split"] == split])
                                  for split in ("exploratory", "locked")}}
    paired = {}
    transfer = arms["transfer-search"]["episodes"]
    for name in ("cold-search", "random-search"):
        base = arms[name]["episodes"]
        locked_pairs = [(t, b) for t, b in zip(transfer, base) if t["split"] == "locked"]
        paired[name] = {"transfer_only_solved": sum(t["solved"] and not b["solved"] for t, b in locked_pairs),
                        "baseline_only_solved": sum(b["solved"] and not t["solved"] for t, b in locked_pairs),
                        "both_solved": sum(t["solved"] and b["solved"] for t, b in locked_pairs),
                        "neither_solved": sum(not t["solved"] and not b["solved"] for t, b in locked_pairs)}
    # Evidence gate: do not propose promotion when the external target
    # solves nothing or loses to either equal-ceiling baseline. Even a
    # successful comparison would only justify review, not authorization.
    target = arms["transfer-search"]["metrics"]["locked"]
    controls = [arms[name]["metrics"]["locked"] for name in ("cold-search", "random-search")]
    if target["solved"] == 0:
        gate = {"verdict": "rejected", "reason": "zero-external-target-solves"}
    elif any(target["solved"] < baseline["solved"] for baseline in controls):
        gate = {"verdict": "rejected", "reason": "lower-accuracy-than-equal-ceiling-control"}
    elif all(target["solved"] > baseline["solved"] for baseline in controls):
        gate = {"verdict": "review-only", "reason": "more-exact-solves-than-both-controls"}
    elif (all(target["solved"] == baseline["solved"] for baseline in controls)
          and all(target["modeled_work"] < baseline["modeled_work"] for baseline in controls)):
        gate = {"verdict": "review-only", "reason": "nonzero-parity-and-lower-target-work-only"}
    else:
        gate = {"verdict": "rejected", "reason": "no-decisive-advantage-over-both-controls"}
    gate["execution_approved"] = False
    if store.load(source.snapshot_pin).records[0].digest != source.record_digest:
        raise AssertionError("Source snapshot changed")
    result = {"schema": "tcna-m11-cross-domain@1", "code_ref": "m11-arc@1",
              "environment": {"python": platform.python_version(), "implementation": platform.python_implementation()},
              "arc_commit": suite.commit, "manifest_digest": suite.manifest_digest,
              "case_content_digest": digest([asdict(t) for t in suite.exploratory + suite.locked]),
              "source": asdict(source), "transfer_proof": asdict(proof),
              "candidate_ceiling": CANDIDATE_CEILING, "work_ceiling_per_task": MAX_WORK, "seed": SEED,
              "exploratory_tasks": len(suite.exploratory), "locked_tasks": len(suite.locked),
              "work_kind": "modeled grid cell visits/writes; source and compatibility work separate; no elapsed time",
              "provider_calls": 0, "execution_approved": False, "independent_review_completed": False,
              "superiority_established": False, "paired_locked": paired, "transfer_gate": gate, "arms": arms,
              "local_axis_probe": _local_probe(proof)}
    result["evidence_digest"] = digest(result)
    return result
