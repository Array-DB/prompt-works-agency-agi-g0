"""M7 fixed-arm, grouped, reproducible evaluation using M3 statistics."""
from __future__ import annotations

from dataclasses import asdict, replace
import platform

from .assemblies import (
    AssemblyArm, AssemblyLimits, AudioSamples, GrayImage, MediaPacket, execute_assembly,
)
from .configuration import _canonical, _id
from .evaluation import (
    EvaluationDataset, EvaluationPolicy, EvaluationReport, EvaluationTask, Trial,
    _hash, paired_group_interval, summarize,
)

SCHEMA = "m7-assembly-evaluation@1"


def packet_inputs(packet: MediaPacket) -> tuple[str, ...]:
    """Represent canonical packet encoding in M3's bounded string fields."""
    payload = packet.to_json()
    return tuple(payload[i:i + 512] for i in range(0, len(payload), 512))


def fixture_dataset(seed: int = 369) -> EvaluationDataset:
    """100 synthetic groups (three tasks each), independent explicit labels.

    Groups share an item ID but never cross partitions. Expected labels come
    from fixed fixture cases, not the assembly feature or fusion functions.
    """
    rows = []
    for i in range(100):
        group = f"item-{i:03d}"
        tag = f" {group.upper()} "
        base = f"text:{group}"
        cases = (
            (MediaPacket(tag, GrayImage(2, 2, (255, 255, 0, 2)),
                         AudioSamples((0, -16000, 1, 200))),
             (base, "image:bright", "audio:quiet", "inspection:review")),
            (MediaPacket(tag), (base, "inspection:normal")),
            (MediaPacket(tag, GrayImage(2, 2, (0, 1, 128, 127))) if i % 2 == 0
             else MediaPacket(tag, audio=AudioSamples((-16384, 0, 12, 20))),
             (base, "image:dark", "inspection:normal") if i % 2 == 0
             else (base, "audio:loud", "inspection:review")),
        )
        for j, (packet, expected) in enumerate(cases):
            rows.append(EvaluationTask(f"{group}-{j}", group, packet_inputs(packet), expected))
    return EvaluationDataset.grouped(tuple(rows), seed=seed)


def evaluate_assemblies(dataset: EvaluationDataset, policy: EvaluationPolicy,
                        limits: AssemblyLimits, *, code_ref: str) -> EvaluationReport:
    """Freeze three arms; evaluate all splits without selection or retuning.

    M3's group split, accuracy, repeat reliability and paired bootstrap are
    reused. Failed trials charge the effective work allowance, not zero.
    The report cannot grant capability authority or establish superiority.
    """
    if (type(dataset) is not EvaluationDataset or type(policy) is not EvaluationPolicy
            or type(limits) is not AssemblyLimits):
        raise ValueError("Explicit dataset, policy and limits required")
    _id(code_ref)
    partitions = ("development", "validation", "test")
    all_tasks = tuple(t for split in partitions for t in getattr(dataset, split))
    if len(all_tasks) * len(AssemblyArm) * policy.repeats > policy.max_calls:
        raise ValueError("Evaluation call budget exceeded")
    if len({t.group for t in dataset.test}) * policy.bootstrap_samples > 5_000_000:
        raise ValueError("Paired bootstrap budget exceeded")
    effective = replace(limits, max_work_units=min(limits.max_work_units, policy.max_work_units))
    packets = {}
    seen = set()
    for task in all_tasks:
        packet = MediaPacket.from_json("".join(task.inputs))
        if task.inputs != packet_inputs(packet) or packet.digest in seen:
            raise ValueError("Noncanonical or duplicate multimodal packet")
        seen.add(packet.digest)
        packets[task.task_id] = packet
    summaries, evidence = {}, []
    for split in partitions:
        summaries[split] = {}
        for arm in AssemblyArm:
            trials, outcomes = [], []
            for task in getattr(dataset, split):
                for repeat in range(policy.repeats):
                    seed = int(_hash([policy.seed, split, task.task_id, repeat])[:16], 16)
                    outcome = execute_assembly(packets[task.task_id], arm, epoch=repeat,
                                               seed=seed, limits=effective)
                    trial = Trial(split, arm.value, task.task_id, task.group, repeat, seed,
                                  outcome.output, outcome.failure is None and outcome.output == task.expected,
                                  effective.max_work_units if outcome.failure else outcome.work_units,
                                  outcome.failure)
                    trials.append(trial)
                    outcomes.append(outcome)
                    evidence.append({"trial": asdict(trial), "assembly": asdict(outcome)})
            summary = summarize(tuple(trials))
            for metric in ("primitive_work", "coordination_work", "nodes", "expansions", "messages"):
                summary[f"mean_{metric}"] = sum(getattr(o, metric) for o in outcomes) / len(outcomes)
            summaries[split][arm.value] = summary
    test = summaries["test"]
    candidate = test["recursive"]
    comparisons, reasons = {}, []
    for name in ("flat", "shallow"):
        control = test[name]
        interval = paired_group_interval(candidate, control, seed=policy.seed,
                                         samples=policy.bootstrap_samples)
        ratio = candidate["mean_work_units"] / control["mean_work_units"]
        comparisons[name] = {**interval, "charged_work_ratio": ratio}
        if interval["accuracy_gain"] < policy.min_accuracy_gain or interval["lower_95"] <= 0:
            reasons.append(f"no-supported-accuracy-gain-vs-{name}")
        if ratio > policy.max_cost_ratio:
            reasons.append(f"work-ratio-exceeds-limit-vs-{name}")
    if candidate["groups"] < policy.min_test_groups:
        reasons.append("insufficient-test-groups")
    if candidate["failures"] or candidate["reliability"] < policy.min_reliability:
        reasons.append("candidate-reliability-gate")
    if any(test[name]["failures"] for name in ("flat", "shallow")):
        reasons.append("control-failure")
    return EvaluationReport(_canonical({
        "schema": SCHEMA, "code_ref": code_ref, "python_version": platform.python_version(),
        "dataset_digest": dataset.digest, "policy": asdict(policy), "limits": asdict(effective),
        "arm_ids": [a.value for a in AssemblyArm], "selection": "none-fixed-arms",
        "summaries": summaries, "comparisons": comparisons,
        "eligible_for_review": not reasons, "reasons": reasons,
        "runtime_authority": False, "trials": evidence,
    }))
