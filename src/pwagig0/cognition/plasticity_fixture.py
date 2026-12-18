"""M4 synthetic identity-transport fixture (no model, tool, or runtime calls)."""
from .configuration import CapabilityAssignment, CapabilityContract, CognitiveConfiguration, ConfigurationPolicy
from .evaluation import AdapterResult, EvaluationDataset, EvaluationPolicy, EvaluationTask
from .plasticity import EdgeKey, PlasticityPolicy
from .weighted_matrix import RouteConstraints, SpatialKind, WeightedCapabilityMatrix
from ..geometry import Position

START = Position(0, 0, 1)
LEFT = Position(0, 1, 1)
RIGHT = Position(1, 0, 1)
CENTER = Position(1, 1, 1)
TARGET = Position(2, 1, 1)
BAD_EDGE = (START, LEFT)
EDGES = frozenset((BAD_EDGE, (LEFT, CENTER), (START, RIGHT), (RIGHT, CENTER), (CENTER, TARGET)))


def fixture_source() -> CognitiveConfiguration:
    matrix = WeightedCapabilityMatrix.construct()
    patterns = ("planning", "rag", "reflection")
    policy = ConfigurationPolicy(
        routing=RouteConstraints(frozenset({START, LEFT, RIGHT, CENTER, TARGET}), frozenset({SpatialKind.AXIS}),
                                 3, 3, allowed_edges=EDGES),
        contracts=(CapabilityContract("identity-transport@1", frozenset({START})),),
        allowed_patterns=frozenset(patterns), max_pattern_operations=18,
    )
    return CognitiveConfiguration(matrix, (CapabilityAssignment("identity-transport@1", START),),
                                  patterns, START, TARGET, policy)


def fixture_policy(seed: int = 369) -> PlasticityPolicy:
    return PlasticityPolicy(EDGES, EvaluationPolicy(seed=seed))


def fixture_dataset(seed: int = 369) -> EvaluationDataset:
    rows = []
    for i in range(30):
        group = f"transport-family-{i:02d}"
        for tag in ("fragile", "stable"):
            inputs = (f"m4-{i:02d}-{tag}", tag)
            rows.append(EvaluationTask(f"{group}-{tag}", group, inputs, inputs))
    return EvaluationDataset.grouped(tuple(rows), seed=seed)


def transport_adapter(edge: EdgeKey, inputs: tuple[str, ...], seed: int, allowance: int) -> AdapterResult:
    """Visit each input field once. One edge deterministically corrupts fragile records."""
    work = max(1, len(inputs))
    if work > allowance:
        raise ValueError("Fixture work allowance exhausted")
    output = ("corrupted", *inputs[1:]) if edge == BAD_EDGE and "fragile" in inputs else inputs
    return AdapterResult(output, work)
