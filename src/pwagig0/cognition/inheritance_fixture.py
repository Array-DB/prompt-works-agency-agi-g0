"""M6 controlled public synthetic source/target domains with independently labelled tasks."""
from .evaluation import EvaluationTask
from .inheritance import (
    InheritancePolicy, Primitive, Recipe, ResearchTargetHost, SourceCorpus, SourceReview,
    TargetApproval, TaskPartition, _INTERFACE, source_review_scope,
)


def _partition(dataset_id: str, domain: str, author: str, reviewer: str, prefix: str,
               groups: int) -> TaskPartition:
    rows = []
    for i in range(groups):
        key = f"{prefix}-{i:02d}"
        group = f"{prefix}-family-{i:02d}"
        rows.extend((
            EvaluationTask(group+"-a", group,
                           (f"active| {key.upper()} ", f"active|{key}", "inactive|discard",
                            "active|   ", "malformed", f"ACTIVE| Z-{key}"),
                           (key, f"z-{key}")),
            EvaluationTask(group+"-b", group,
                           (f"ACTIVE| {key}-Straße ", f"active|{key}-STRASSE",
                            f"inactive|old-{key}", f"active| a-{key}", "active| ",
                            "active|extra|separator"),
                           (f"a-{key}", f"{key}-strasse")),
        ))
    return TaskPartition(dataset_id, domain, author, reviewer, tuple(rows))


def fixture_source() -> SourceCorpus:
    return SourceCorpus(
        _partition("m6-inventory-dev-v1", "inventory", "demo-source-author-a",
                   "demo-source-reviewer-a", "stock-dev", 12),
        _partition("m6-inventory-val-v1", "inventory", "demo-source-author-b",
                   "demo-source-reviewer-b", "stock-val", 8),
    )


def fixture_target() -> TaskPartition:
    return _partition("m6-library-target-v1", "library-catalog", "demo-target-author",
                      "demo-target-reviewer", "catalog-target", 20)


def fixture_host() -> ResearchTargetHost:
    # Same primitive grants for before/after/direct. The existing target recipe
    # only normalizes records; the portable recipe supplies missing composition.
    return ResearchTargetHost("demo-target-host", "library-catalog", "catalog-specialist",
                              _INTERFACE, frozenset(Primitive), Recipe((Primitive.NORMALIZE,)))


def fixture_review(discovery) -> SourceReview:
    scope = source_review_scope(discovery, compatible_roles=("catalog-specialist",),
                                patterns=("planning", "tool_use", "reflection"))
    return SourceReview(discovery.capability_ref, discovery.selected_recipe.digest,
                        discovery.report.digest, scope, "demo-source-review-host", True)


def fixture_approval(artifact, target, host, policy: InheritancePolicy, *,
                     code_ref: str = "m6-recipe-fixture-v1") -> TargetApproval:
    return TargetApproval(artifact.digest, host.digest, target.stamp.dataset_digest,
                          policy.digest, code_ref, host.host_id, True)
