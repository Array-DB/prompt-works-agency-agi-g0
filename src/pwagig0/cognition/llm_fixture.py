"""M5 fixed, public synthetic text task and M2 candidate; never uses M4 rejected weights."""
from .configuration import CapabilityAssignment, CapabilityContract, CognitiveConfiguration, ConfigurationPolicy
from .evaluation import EvaluationDataset, EvaluationTask
from .llm_integration import GraphPromptWorkflow, PromptCapability
from .rotor_dynamics import RotorDynamics, RotorTransform, TransformKind
from .weighted_matrix import RouteConstraints, SpatialKind, WeightedCapabilityMatrix
from ..geometry import Position


def fixture_dataset(seed: int = 369) -> EvaluationDataset:
    rows = []
    for i in range(10):
        group = f"llm-text-family-{i:02d}"
        key = f"entry-{i:02d}"
        rows.extend((
            EvaluationTask(group+"-a", group, ("  B ", f" {key.upper()} ", key, "b", ""),
                           ("b", key)),
            EvaluationTask(group+"-b", group, (f"Z{i:02d} ", f"z{i:02d}", " STRAẞE ", "strasse", " "),
                           ("strasse", f"z{i:02d}")),
        ))
    return EvaluationDataset.grouped(tuple(rows), seed=seed)


def fixture_workflows(seed: int = 369):
    source, first, center, target = (Position(0,0,1), Position(0,1,1), Position(1,1,1), Position(2,1,1))
    refs = ("prompt-normalize@1", "prompt-deduplicate@1", "prompt-order@1")
    positions = (first, center, target)
    patterns = ("planning", "reflection", "critic_reviewer")
    matrix = WeightedCapabilityMatrix.construct()
    limits = RouteConstraints(frozenset((source, *positions)), frozenset({SpatialKind.AXIS}), 3, 3,
                              allowed_edges=frozenset(((source, first), (first, center), (center, target))))
    policy = ConfigurationPolicy(limits, tuple(CapabilityContract(ref, frozenset({p})) for ref, p in zip(refs, positions)),
                                 frozenset(patterns), 18)
    config = CognitiveConfiguration(matrix, tuple(CapabilityAssignment(ref, p) for ref,p in zip(refs, positions)),
                                    patterns, source, target, policy)
    workflow = GraphPromptWorkflow(config, tuple(PromptCapability(ref, focus) for ref,focus in
                                                  zip(refs, ("normalize", "deduplicate", "order"))))
    proposal = RotorDynamics.propose(config, RotorTransform(TransformKind.RECOMPOSE,
                                      pattern_route=("planning", "critic_reviewer", "reflection")),
                                      expected_digest=config.digest, seed=seed)
    return workflow, proposal
