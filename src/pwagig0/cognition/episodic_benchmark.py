"""M9 six-arm sequential research experiment using the M5 provider contract.

Offline by default. No model-generated executable code; only bounded recipes.
Live calls depend on explicit host opt-in and a preflight call ceiling.
"""
from __future__ import annotations

from dataclasses import asdict
from enum import Enum
import json
import platform
import random
from time import perf_counter

from .configuration import _canonical, _id
from .evaluation import EvaluationReport
from .rotor_dynamics import _seed
from .skill_first import (
    Budget, BudgetExceeded, Check, Goal, G0CapabilitySelector, Meter, Path, Recipe,
    ReviewApproval, SkillCandidate, Task, VerifiedSkillLibrary, VerifierPlan,
    audit_candidate, direct_reference, execute_recipe, reference, verify, digest, _terms, _values,
    verification_bank_inputs,
)
from ..geometry import ConstructCube
from ..providers.contracts import ProviderError, ProviderSpec, TextProvider, TextRequest, TextResponse

EPISODES = 100
LEARNING = 80
MAX_LIVE_CALLS = EPISODES * (1 + 4 * 3)
GOAL_HELP = {
    Goal.NORMALIZE: "strip spaces, lowercase, discard empty strings, keep input order and repeats",
    Goal.UNIQUE_SORT: "remove exact duplicates and sort ascending",
    Goal.CANONICAL: "normalize then remove duplicates and sort ascending",
    Goal.REVERSE: "reverse input order, no other changes",
    Goal.CANONICAL_REVERSE: "canonicalize then reverse",
    Goal.NORMALIZE_REVERSE: "normalize then reverse",
    Goal.SORT_REVERSE: "remove exact duplicates, sort ascending, then reverse",
}
_PLANS = {
    Goal.NORMALIZE: ("trim", "fold", "drop-empty"),
    Goal.UNIQUE_SORT: ("unique", "sort"),
    Goal.CANONICAL: ("trim", "fold", "drop-empty", "unique", "sort"),
    Goal.REVERSE: ("reverse",),
    Goal.CANONICAL_REVERSE: ("trim", "fold", "drop-empty", "unique", "sort", "reverse"),
    Goal.NORMALIZE_REVERSE: ("trim", "fold", "drop-empty", "reverse"),
    Goal.SORT_REVERSE: ("unique", "sort", "reverse"),
}


class Arm(str, Enum):
    DIRECT_MODEL = "direct-model"
    DIRECT_REFERENCE = "direct-reference"
    CONVENTIONAL = "conventional-router"
    FULL_ROTOR = "full-rotor"
    GATED = "gated-rotor"
    VSCI = "gated-rotor-vsci"


class OfflineEpisodeProvider:
    """Explicit deterministic stand-in, never an actual LLM.

    Direct answers use the reference; proposals come from a fixed recipe
    table with occasional seeded incorrect first proposals. No test bank,
    task labels, or other arms' state are supplied to this adapter.
    """
    @property
    def spec(self) -> ProviderSpec:
        return ProviderSpec("offline-fixture", "m9-typed-sequence-surrogate@1", "utf8_byte_proxy")

    def generate(self, request: TextRequest) -> TextResponse:
        data = json.loads(request.input_text)
        goal = Goal(data["goal"])
        if data["mode"] == "answer":
            output = reference(goal, tuple(data["values"]))
        else:
            attempt = data["attempt"]
            output = _PLANS[goal]
            if attempt == 0 and request.trial_seed % 5 == 0:
                output = ("trim",) if goal is Goal.REVERSE else ("reverse",)
            elif attempt >= 2:
                output = ("sort",)
        text = _canonical(output)
        units = len(text.encode("utf-8"))
        if units > request.max_output_tokens:
            return TextResponse(self.spec.model_id, "incomplete", None,
                                request.input_bytes, request.max_output_tokens)
        return TextResponse(self.spec.model_id, "completed", text, request.input_bytes, units)


def fixture_tasks(seed: int = 369) -> tuple[Task, ...]:
    """80 acquisition episodes then 20 disjoint frozen evaluation inputs.

    Small declared curriculum starts with atomic skills and then composite
    intents. Remaining goals vary by seed. SORT_REVERSE is test-only.
    No preassigned path outcome or timing of cost crossover.
    """
    _seed(seed)
    rng = random.Random(seed)
    learning_goals = (Goal.NORMALIZE, Goal.UNIQUE_SORT, Goal.REVERSE,
                      Goal.CANONICAL, Goal.CANONICAL_REVERSE, Goal.NORMALIZE_REVERSE)
    goals = list(learning_goals)
    goals.extend(rng.choice(learning_goals) for _ in range(LEARNING - len(goals)))
    test_goals = list(Goal)
    test_goals.extend(rng.choice(tuple(Goal)) for _ in range(EPISODES - LEARNING - len(test_goals)))
    rng.shuffle(test_goals)
    goals.extend(test_goals)
    tasks = []
    for i, goal in enumerate(goals):
        tag = f"item-{i:03d}"
        fields = [" " + tag.upper() + " ", tag, "", " Z ", "a", "a", " B "]
        rng.shuffle(fields)
        query = (f"{goal.value} values" if i % 2 == 0 else
                 f"please {goal.value} these sequence records")
        tasks.append(Task(f"episode-{i:03d}", goal, query, tuple(fields)))
    return tuple(tasks)


def _request(task: Task, mode: str, attempt: int, seed: int, budget: Budget) -> TextRequest:
    # Only public task values and declared semantic contract. No labels,
    # acquisition banks, holdout outcomes, or executable code are supplied.
    if mode == "answer":
        instructions = "Return only a JSON array of strings implementing the stated goal."
    else:
        instructions = (
            "Return only a JSON array of one to six allowed operation names. "
            "trim strips whitespace; fold lowercases ASCII; drop-empty removes empty strings; "
            "unique keeps first occurrence; sort sorts ascending; reverse reverses sequence. "
            "Propose a recipe implementing the goal, not an answer or executable code."
        )
    payload = {"goal": task.goal.value, "semantics": GOAL_HELP[task.goal],
               "query": task.query, "values": task.values, "mode": mode, "attempt": attempt}
    trial_seed = int(digest([seed, task.task_id, mode, attempt])[:16], 16)
    return TextRequest(instructions, _canonical(payload), budget.max_output_units, trial_seed)


def _call(provider: TextProvider, spec: ProviderSpec, request: TextRequest, meter: Meter) -> tuple[str | None, str]:
    if provider.spec != spec:
        raise ProviderError("provider_identity_changed")
    meter.begin_call(request.input_bytes)
    try:
        response = provider.generate(request)
    except Exception:
        # A request may have incurred unknown cost. Abort the whole run;
        # never retry or invent usage.
        raise ProviderError("m9_provider_failure_unknown_usage") from None
    if (type(response) is not TextResponse or response.model_id != spec.model_id
            or response.input_units is None or response.output_units is None):
        raise ProviderError("m9_provider_identity_or_usage_unknown")
    meter.usage(response.input_units, response.output_units)
    return response.text, response.status


def _parse(text: str | None) -> tuple[str, ...] | None:
    if text is None:
        return None
    try:
        decoded = json.loads(text)
        if type(decoded) is not list:
            return None
        values = tuple(decoded)
        _values(values)
        return values
    except (ValueError, TypeError, RecursionError, UnicodeError):
        return None


def _search(task: Task, provider: TextProvider, spec: ProviderSpec, meter: Meter,
            seed: int, attempts: list[dict], *, full: bool, rotor: bool) -> tuple[Recipe | None, tuple[str, ...] | None]:
    """Bounded proposals from the same provider; gates check current output.

    Full explores the entire allowed attempt count. Gated/conventional stop
    at first passing proposal. The four named phases are logical research
    checkpoints; this does not execute M2 graph transformations.
    """
    passed = []
    for attempt in range(meter.budget.max_calls - meter.calls):
        phases = []
        trace = {"attempt": attempt, "phases": phases, "provider_status": "not-called",
                 "recipe_digest": None, "accepted": False}
        attempts.append(trace)
        if rotor:
            meter.charge("routing", 1)
            phases.append("discover")
        trace["provider_status"] = "pending"
        try:
            text, status = _call(provider, spec, _request(task, "recipe", attempt, seed, meter.budget), meter)
        except BudgetExceeded:
            trace["provider_status"] = "budget-exhausted"
            raise
        trace["provider_status"] = status
        if rotor:
            meter.charge("routing", 1)
            phases.append("contrast")
        else:
            meter.charge("routing", 1)
        raw = _parse(text)
        recipe, output, accepted = None, None, False
        if status == "completed" and raw is not None:
            try:
                recipe = Recipe(raw)
            except ValueError:
                pass
        if recipe is not None:
            trace["recipe_digest"] = recipe.digest
            if rotor:
                meter.charge("routing", 1)
                phases.append("synthesize")
            output = execute_recipe(recipe, task.values, meter)
            if rotor:
                meter.charge("routing", 1)
                phases.append("validate")
            accepted = verify(VerifierPlan(task.goal, (Check.EXACT,)), task.values, output, meter)
            if accepted:
                passed.append((recipe, output))
        trace["accepted"] = accepted
        if accepted and not full:
            break
    if not passed:
        return None, None
    recipe, output = min(passed, key=lambda pair: (len(pair[0].operations), pair[0].digest))
    return recipe, output


def _admit(task: Task, recipe: Recipe, library: VerifiedSkillLibrary, meter: Meter) -> str:
    """Explicit trusted local fixture-review policy, not external approval."""
    if library.sealed:
        return "locked"
    # If existing goal is already represented, do not reward duplicates.
    if any(r.candidate.goal is task.goal for r in library.records):
        return "already-covered"
    aliases = tuple(sorted(t for t in _terms(task.query) if len(t) <= 32))[:12]
    candidate = SkillCandidate(task.goal, recipe, aliases or ("task",))
    try:
        audit = audit_candidate(candidate, meter)
        if not audit.eligible:
            return "audit-rejected"
        approval = ReviewApproval(candidate.digest, audit.digest, "m9-local-fixture-review")
        library.admit(candidate, audit, approval, meter)
        return "admitted"
    except BudgetExceeded:
        return "admission-budget-exhausted"
    except ValueError:
        return "review-rejected"


def _episode(task: Task, arm: Arm, library: VerifiedSkillLibrary, provider: TextProvider,
             spec: ProviderSpec, budget: Budget, seed: int, live: bool) -> dict:
    meter = Meter(budget)
    before = library.digest
    route, outcome, recipe, attempts = "none", None, None, []
    selected, admission, failure = (), "not-attempted", None
    fallback = False
    start = perf_counter() if live else None
    try:
        if arm is Arm.DIRECT_REFERENCE:
            route = "prebuilt-reference"
            output = direct_reference(task, meter)
            if verify(VerifierPlan(task.goal, (Check.EXACT,)), task.values, output, meter):
                outcome = output
        elif arm is Arm.DIRECT_MODEL:
            route = "direct-provider"
            attempts.append({"attempt": 0, "provider_status": "pending", "phases": [],
                             "recipe_digest": None, "accepted": False})
            try:
                text, status = _call(provider, spec, _request(task, "answer", 0, seed, budget), meter)
            except BudgetExceeded:
                attempts[-1]["provider_status"] = "budget-exhausted"
                raise
            attempts[-1]["provider_status"] = status
            output = _parse(text)
            if status == "completed" and output is not None and verify(
                    VerifierPlan(task.goal, (Check.EXACT,)), task.values, output, meter):
                outcome = output
                attempts[-1]["accepted"] = True
        else:
            if arm in (Arm.CONVENTIONAL, Arm.VSCI):
                selection = G0CapabilitySelector.select(
                    task, library, meter, allow_compose=arm is Arm.VSCI)
                route = selection.path.value
                selected = selection.skill_digests
                if selection.recipe is not None:
                    candidate = execute_recipe(selection.recipe, task.values, meter)
                    if verify(VerifierPlan(task.goal, (Check.EXACT,)), task.values, candidate, meter):
                        recipe, outcome = selection.recipe, candidate
                    else:
                        fallback = True
            if outcome is None:
                route = Path.ROTOR.value if arm is not Arm.CONVENTIONAL else "conventional-proposal"
                recipe, outcome = _search(task, provider, spec, meter, seed, attempts,
                                                   full=arm is Arm.FULL_ROTOR,
                                                   rotor=arm is not Arm.CONVENTIONAL)
            if outcome is not None and recipe is not None and arm in (Arm.CONVENTIONAL, Arm.VSCI):
                admission = _admit(task, recipe, library, meter)
        if outcome is None:
            failure = "no-verified-output"
    except BudgetExceeded:
        failure = "episode-budget-exhausted"
        outcome = None
    elapsed = round((perf_counter() - start) * 1000, 3) if live else None
    return {"task_id": task.task_id, "goal": task.goal.value, "route": route,
            "fallback": fallback, "selected_skills": list(selected), "attempts": attempts,
            "output": outcome, "correct": outcome is not None, "failure": failure,
            "library_before": before, "library_after": library.digest,
            "library_size": len(library.records), "locked": library.sealed,
            "admission": admission, "cost": meter.payload(),
            "charged_work": budget.max_work if failure else meter.total_work,
            "elapsed_ms": elapsed}


def benchmark(tasks: tuple[Task, ...], provider: TextProvider, *, budget: Budget = Budget(),
              seed: int = 369, code_ref: str = "m9-fixture@1", allow_live_provider: bool = False,
              confirmed_max_calls: int | None = None, allow_live_fixture_review: bool = False) -> EvaluationReport:
    """Replay the same public ordered tasks on six isolated empty libraries.

    The reference is prebuilt and reported separately. Both conventional
    and VSCI may acquire skills in development under identical audited
    admission. The last 20 tasks never mutate any library.
    """
    _seed(seed)
    _id(code_ref)
    if type(budget) is not Budget or type(tasks) is not tuple or len(tasks) != EPISODES:
        raise ValueError("Require explicit 100-episode protocol")
    if any(type(t) is not Task for t in tasks):
        raise ValueError("Typed tasks required")
    if (len({t.task_id for t in tasks}) != EPISODES
            or len({t.fingerprint for t in tasks}) != EPISODES
            or len({t.values for t in tasks}) != EPISODES
            or any(t.values in verification_bank_inputs() for t in tasks)):
        raise ValueError("Duplicate or leaked episode input")
    spec = provider.spec
    if type(spec) is not ProviderSpec:
        raise ValueError("Explicit trusted provider specification required")
    live = spec.usage_kind == "provider_reported_tokens"
    planned_calls = EPISODES * (1 + 4 * budget.max_calls)
    if live:
        if (allow_live_provider is not True or allow_live_fixture_review is not True
                or type(confirmed_max_calls) is not int or confirmed_max_calls != planned_calls):
            raise PermissionError("Live trial requires provider opt-in, fixture review and exact worst-case call ceiling")
    elif allow_live_provider or allow_live_fixture_review or confirmed_max_calls is not None:
        raise ValueError("Live-only approval options with offline provider")
    result = {}
    for arm in Arm:
        library = VerifiedSkillLibrary()
        rows = []
        cumulative = {"charged_work": 0, "input_units": 0, "output_units": 0, "calls": 0}
        for i, task in enumerate(tasks):
            if i == LEARNING:
                library.freeze()
            row = _episode(task, arm, library, provider, spec, budget, seed, live)
            row["partition"] = "learning" if i < LEARNING else "locked"
            for key in cumulative:
                cumulative[key] += row["charged_work"] if key == "charged_work" else row["cost"][key]
            row["cumulative"] = dict(cumulative)
            rows.append(row)
        metrics = {}
        for partition, subset in (("learning", rows[:LEARNING]), ("locked", rows[LEARNING:]), ("all", rows)):
            metrics[partition] = {
                "tasks": len(subset), "correct": sum(r["correct"] for r in subset),
                "accuracy": sum(r["correct"] for r in subset) / len(subset),
                "failures": sum(r["failure"] is not None for r in subset),
                "charged_work": sum(r["charged_work"] for r in subset),
                "actual_local_work": sum(r["cost"]["total_work"] for r in subset),
                "input_units": sum(r["cost"]["input_units"] for r in subset),
                "output_units": sum(r["cost"]["output_units"] for r in subset),
                "calls": sum(r["cost"]["calls"] for r in subset),
                "routes": {k: sum(r["route"] == k for r in subset) for k in sorted({r["route"] for r in subset})},
                "admissions": sum(r["admission"] == "admitted" for r in subset),
                "elapsed_ms": round(sum(r["elapsed_ms"] for r in subset), 3) if live else None,
            }
        result[arm.value] = {"reference_only": arm is Arm.DIRECT_REFERENCE, "metrics": metrics,
                             "episodes": rows, "final_library": [asdict(r) for r in library.records],
                             "final_library_digest": library.digest}
    comparisons = {}
    for split in ("locked", "all"):
        candidate = result[Arm.VSCI.value]["metrics"][split]
        comparisons[split] = {}
        for arm in Arm:
            if arm is Arm.VSCI:
                continue
            control = result[arm.value]["metrics"][split]
            usage = candidate["input_units"] + candidate["output_units"]
            control_usage = control["input_units"] + control["output_units"]
            comparisons[split][arm.value] = {
                "accuracy_gain": candidate["accuracy"] - control["accuracy"],
                "local_work_ratio": candidate["charged_work"] / control["charged_work"]
                    if control["charged_work"] else None,
                "provider_calls_ratio": candidate["calls"] / control["calls"] if control["calls"] else None,
                "provider_usage_ratio": usage / control_usage if control_usage else None,
            }
    return EvaluationReport(_canonical({
        "schema": "tcna-m9-episodic@1",
        "protocol": {"episodes": EPISODES, "learning": LEARNING, "locked": EPISODES - LEARNING,
                     "seed": seed, "code_ref": code_ref, "budget": asdict(budget),
                     "g0_coordinate": ConstructCube.center().address, "skill_schema": tasks[0].schema,
                     "holdout_feedback": "for current output only; no library updates",
                     "planned_call_ceiling": planned_calls, "dataset_digest": digest([asdict(t) for t in tasks]),
                     "provider": asdict(spec), "review": "declared-local-fixture-only",
                     "environment": {"python": platform.python_version(),
                                     "implementation": platform.python_implementation()}},
        "arms": result, "comparisons_vs_vsci": comparisons, "live_provider": live, "usage_kind": spec.usage_kind,
        "work_kind": "modeled local field visits/checks; failed episodes charged full local allowance",
        "execution_approved": False, "independent_review_completed": False,
        "superiority_established": False, "timing_measured": live,
    }))
