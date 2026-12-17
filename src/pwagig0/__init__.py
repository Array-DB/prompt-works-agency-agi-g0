"""PromptWorks Agency + AGI-G0 experimental research bridge, version 0.1.0."""
from .geometry import ConstructCube, Position, CubeAddress, execute_cube
from .patterns import PatternEngine, CANONICAL, STRATEGIES
from .rotor import EffectoMotor, contextual
from .capabilities import CapabilityPackage, CapabilityRegistry, transfer_capability
from .compiler import CognitiveCompiler, construct_capability
from .evidence import EvidenceLedger
from .graph import CapabilityGraph

__version__ = "0.1.0"
__all__ = ["ConstructCube", "Position", "CubeAddress", "execute_cube",
           "PatternEngine", "CANONICAL", "STRATEGIES", "EffectoMotor", "contextual",
           "CapabilityPackage", "CapabilityRegistry", "transfer_capability",
           "CognitiveCompiler", "construct_capability", "EvidenceLedger", "CapabilityGraph"]
from .matrix import NeuralCapabilityMatrix, ROTOR_ANCHORS
__all__.extend(["NeuralCapabilityMatrix", "ROTOR_ANCHORS"])
from .talents import discover_talent, discover_pattern_routes
from .rotor import assemble_talent_genome, TalentGenome
__all__.extend(["discover_talent", "discover_pattern_routes", "assemble_talent_genome", "TalentGenome"])
from .adapters import ingest_agency_cube, ingest_agency_rotor, inspect_agi_g0_module
__all__.extend(["ingest_agency_cube", "ingest_agency_rotor", "inspect_agi_g0_module"])
