"""M7: bounded, offline multimodal assemblies and deterministic epoch barriers.

No model calls, threads, production handlers, permission changes or weight updates.
The cube is a sparse address space; only occupied branches are materialized.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import json
import random
from types import MappingProxyType

from ..geometry import CENTER, CubeAddress, Position
from .configuration import _canonical, _digest
from .evaluation import _hash
from .rotor_dynamics import _seed


class Modality(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"


MODALITIES = tuple(Modality)
ROOT = CubeAddress((Position(*CENTER),))
SLOTS = MappingProxyType({mode: Position(0, 1, i) for i, mode in enumerate(MODALITIES)})
LEAF = Position(0, 0, 0)


@dataclass(frozen=True)
class GrayImage:
    """Small row-major grayscale raster, 8-bit pixels."""
    width: int
    height: int
    pixels: tuple[int, ...]

    def __post_init__(self) -> None:
        if (type(self.width) is not int or type(self.height) is not int
                or not 1 <= self.width <= 8 or not 1 <= self.height <= 8
                or type(self.pixels) is not tuple
                or len(self.pixels) != self.width * self.height
                or any(type(p) is not int or not 0 <= p <= 255 for p in self.pixels)):
            raise ValueError("Expected bounded 8-bit grayscale raster")


@dataclass(frozen=True)
class AudioSamples:
    """Short signed 16-bit mono PCM vector (no codec or audio model)."""
    samples: tuple[int, ...]

    def __post_init__(self) -> None:
        if (type(self.samples) is not tuple or not 1 <= len(self.samples) <= 64
                or any(type(s) is not int or not -32768 <= s <= 32767 for s in self.samples)):
            raise ValueError("Expected bounded signed 16-bit PCM samples")


@dataclass(frozen=True)
class MediaPacket:
    text: str | None = None
    image: GrayImage | None = None
    audio: AudioSamples | None = None

    def __post_init__(self) -> None:
        if self.text is not None and (type(self.text) is not str
                or not self.text.strip() or len(self.text) > 64
                or not self.text.isascii() or not self.text.isprintable()):
            raise ValueError("Expected nonblank printable ASCII text of at most 64 characters")
        if self.image is not None and type(self.image) is not GrayImage:
            raise ValueError("Invalid image")
        if self.audio is not None and type(self.audio) is not AudioSamples:
            raise ValueError("Invalid audio")
        if not self.active:
            raise ValueError("Empty packet")

    @property
    def active(self) -> tuple[Modality, ...]:
        return tuple(m for m in MODALITIES if getattr(self, m.value) is not None)

    @property
    def digest(self) -> str:
        return _hash(asdict(self))

    def to_json(self) -> str:
        return _canonical(asdict(self))

    @classmethod
    def from_json(cls, value: str) -> MediaPacket:
        if type(value) is not str or len(value) > 2048:
            raise ValueError("Invalid serialized packet")
        obj = json.loads(value)
        if type(obj) is not dict or set(obj) != {"text", "image", "audio"}:
            raise ValueError("Invalid packet schema")
        image, audio = obj["image"], obj["audio"]
        if image is not None:
            if (type(image) is not dict or set(image) != {"width", "height", "pixels"}
                    or type(image["pixels"]) is not list):
                raise ValueError("Invalid raster schema")
            image = GrayImage(image["width"], image["height"], tuple(image["pixels"]))
        if audio is not None:
            if (type(audio) is not dict or set(audio) != {"samples"}
                    or type(audio["samples"]) is not list):
                raise ValueError("Invalid waveform schema")
            audio = AudioSamples(tuple(audio["samples"]))
        result = cls(obj["text"], image, audio)
        if result.to_json() != value:
            raise ValueError("Require canonical packet encoding")
        return result


@dataclass(frozen=True)
class Feature:
    modality: Modality
    value: str

    def __post_init__(self) -> None:
        if type(self.modality) is not Modality or type(self.value) is not str:
            raise ValueError("Invalid feature type")
        if self.modality is Modality.TEXT:
            if (not self.value or len(self.value) > 64 or not self.value.isascii()
                    or not self.value.isprintable() or self.value != self.value.strip().casefold()):
                raise ValueError("Invalid text feature")
        elif self.value not in ({"bright", "dark"} if self.modality is Modality.IMAGE
                                else {"loud", "quiet"}):
            raise ValueError("Invalid modality feature")


class NodeKind(str, Enum):
    FUSE = "fuse"
    RELAY = "relay"
    FEATURE = "feature"


@dataclass(frozen=True)
class AssemblyNode:
    address: CubeAddress
    kind: NodeKind
    modality: Modality | None

    def __post_init__(self) -> None:
        if (type(self.address) is not CubeAddress or type(self.address.path) is not tuple
                or any(type(p) is not Position for p in self.address.path)
                or type(self.kind) is not NodeKind
                or (self.kind is NodeKind.FUSE and self.modality is not None)
                or (self.kind is not NodeKind.FUSE and type(self.modality) is not Modality)):
            raise ValueError("Invalid assembly node")


def _nodes(active: tuple[Modality, ...], depth: int) -> tuple[AssemblyNode, ...]:
    nodes = [AssemblyNode(ROOT, NodeKind.FUSE, None)]
    for mode in active:
        branch = ROOT.child(SLOTS[mode])
        if depth == 3:
            nodes.append(AssemblyNode(branch, NodeKind.RELAY, mode))
            branch = branch.child(LEAF)
        nodes.append(AssemblyNode(branch, NodeKind.FEATURE, mode))
    return tuple(nodes)


@dataclass(frozen=True)
class AssemblyPlan:
    """A closed, canonical tree. Every edge is an address-prefix relation."""
    active: tuple[Modality, ...]
    depth: int
    nodes: tuple[AssemblyNode, ...]

    def __post_init__(self) -> None:
        if (type(self.depth) is not int or self.depth not in (2, 3)
                or type(self.active) is not tuple or not self.active
                or any(type(m) is not Modality for m in self.active)
                or self.active != tuple(m for m in MODALITIES if m in self.active)
                or type(self.nodes) is not tuple
                or any(type(n) is not AssemblyNode for n in self.nodes)
                or self.nodes != _nodes(self.active, self.depth)):
            raise ValueError("Invalid or noncanonical assembly topology")

    @classmethod
    def build(cls, packet: MediaPacket, *, depth: int = 3) -> AssemblyPlan:
        if type(packet) is not MediaPacket or type(depth) is not int or depth not in (2, 3):
            raise ValueError("Expected packet and depth 2 or 3")
        return cls(packet.active, depth, _nodes(packet.active, depth))

    @property
    def digest(self) -> str:
        return _hash(asdict(self))

    @property
    def expansions(self) -> int:
        return sum(n.kind is not NodeKind.FEATURE for n in self.nodes)

    def children(self, parent: CubeAddress) -> tuple[AssemblyNode, ...]:
        if parent not in {n.address for n in self.nodes}:
            raise ValueError("Parent outside plan")
        return tuple(n for n in self.nodes if n.address.path[:-1] == parent.path)


@dataclass(frozen=True)
class AssemblyLimits:
    max_depth: int = 3
    max_nodes: int = 7
    max_expansions: int = 4
    max_messages: int = 6
    max_work_units: int = 256

    def __post_init__(self) -> None:
        for name, lo, hi in (("max_depth", 1, 3), ("max_nodes", 1, 7),
                             ("max_expansions", 0, 4), ("max_messages", 0, 6),
                             ("max_work_units", 1, 4096)):
            value = getattr(self, name)
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError(f"{name} outside bounded range")


@dataclass(frozen=True)
class AssemblyEnvelope:
    epoch: int
    packet_digest: str
    plan_digest: str
    source: CubeAddress
    feature: Feature

    def __post_init__(self) -> None:
        _seed(self.epoch)
        _digest(self.packet_digest)
        _digest(self.plan_digest)
        if (type(self.source) is not CubeAddress or type(self.source.path) is not tuple
                or any(type(p) is not Position for p in self.source.path)
                or type(self.feature) is not Feature):
            raise ValueError("Invalid message")


class Barrier:
    """One-use in-process rendezvous; no partial reads or unordered fusion."""

    def __init__(self, plan: AssemblyPlan, parent: CubeAddress, *,
                 epoch: int, packet_digest: str) -> None:
        _seed(epoch)
        _digest(packet_digest)
        if type(plan) is not AssemblyPlan:
            raise ValueError("Expected canonical plan")
        self._expected = {n.address: n.modality for n in plan.children(parent)}
        if not self._expected:
            raise ValueError("Barrier requires children")
        self._epoch, self._packet, self._plan = epoch, packet_digest, plan.digest
        self._received: dict[CubeAddress, Feature] = {}
        self._sealed = False

    def accept(self, message: AssemblyEnvelope) -> None:
        if self._sealed:
            raise ValueError("Barrier already sealed")
        if (type(message) is not AssemblyEnvelope or message.epoch != self._epoch
                or message.packet_digest != self._packet or message.plan_digest != self._plan):
            raise ValueError("Message epoch, packet or plan mismatch")
        if message.source not in self._expected:
            raise ValueError("Unexpected producer")
        if message.source in self._received:
            raise ValueError("Duplicate producer")
        if message.feature.modality is not self._expected[message.source]:
            raise ValueError("Incompatible modality")
        self._received[message.source] = message.feature

    def finish(self) -> tuple[Feature, ...]:
        if self._sealed or self._received.keys() != self._expected.keys():
            raise ValueError("Barrier incomplete or already sealed")
        self._sealed = True
        return tuple(sorted(self._received.values(), key=lambda f: MODALITIES.index(f.modality)))


def _cost(packet: MediaPacket, mode: Modality) -> int:
    if mode is Modality.TEXT:
        return len(packet.text)
    if mode is Modality.IMAGE:
        return len(packet.image.pixels)
    return len(packet.audio.samples)


def _extract(packet: MediaPacket, mode: Modality) -> Feature:
    if mode is Modality.TEXT:
        value = packet.text.strip().casefold()
    elif mode is Modality.IMAGE:
        pixels = packet.image.pixels
        value = "bright" if sum(pixels) >= 128 * len(pixels) else "dark"
    else:
        value = "loud" if max(abs(x) for x in packet.audio.samples) >= 16384 else "quiet"
    return Feature(mode, value)


def _fuse(features: tuple[Feature, ...]) -> tuple[str, ...]:
    review = any((f.modality, f.value) in ((Modality.IMAGE, "bright"),
                                         (Modality.AUDIO, "loud")) for f in features)
    return tuple(f"{f.modality.value}:{f.value}" for f in features) + (
        "inspection:review" if review else "inspection:normal",)


class AssemblyArm(str, Enum):
    FLAT = "flat"
    SHALLOW = "shallow"
    RECURSIVE = "recursive"


@dataclass(frozen=True)
class AssemblyOutcome:
    arm: AssemblyArm
    epoch: int
    packet_digest: str
    plan_digest: str | None
    output: tuple[str, ...] | None
    primitive_work: int
    coordination_work: int
    nodes: int
    expansions: int
    depth: int
    messages: int
    delivery_order: tuple[CubeAddress, ...]
    failure: str | None

    @property
    def work_units(self) -> int:
        return self.primitive_work + self.coordination_work


def execute_assembly(packet: MediaPacket, arm: AssemblyArm, *,
                     epoch: int, seed: int,
                     limits: AssemblyLimits = AssemblyLimits()) -> AssemblyOutcome:
    """Preflight fixed work and resources, then evaluate one logical epoch.

    One unit per input element and fused feature; one per planned node,
    accepted envelope, and sealed barrier. Proxy, not wall time.
    """
    _seed(epoch)
    _seed(seed)
    if type(packet) is not MediaPacket or type(arm) is not AssemblyArm or type(limits) is not AssemblyLimits:
        raise ValueError("Require typed packet, arm and limits")
    count = len(packet.active)
    plan = None if arm is AssemblyArm.FLAT else AssemblyPlan.build(
        packet, depth=2 if arm is AssemblyArm.SHALLOW else 3)
    nodes = len(plan.nodes) if plan else 0
    depth = plan.depth if plan else 0
    expansions = plan.expansions if plan else 0
    messages = nodes - 1 if plan else 0
    primitive = sum(_cost(packet, m) for m in packet.active) + count
    coordination = nodes + messages + expansions
    digest = plan.digest if plan else None
    if (depth > limits.max_depth or nodes > limits.max_nodes
            or expansions > limits.max_expansions or messages > limits.max_messages
            or primitive + coordination > limits.max_work_units):
        return AssemblyOutcome(arm, epoch, packet.digest, digest, None, 0, 0,
                               0, 0, 0, 0, (), "budget-exceeded")
    if plan is None:
        output = _fuse(tuple(_extract(packet, m) for m in packet.active))
        return AssemblyOutcome(arm, epoch, packet.digest, None, output, primitive,
                               0, 0, 0, 0, 0, (), None)

    # Deliver independent leaf results in seeded order. Relay only after its
    # own barrier closes. Root receives independently shuffled relay results.
    rng = random.Random(seed)
    barriers = {n.address: Barrier(plan, n.address, epoch=epoch, packet_digest=packet.digest)
                for n in plan.nodes if n.kind is not NodeKind.FEATURE}
    leaves = [n for n in plan.nodes if n.kind is NodeKind.FEATURE]
    rng.shuffle(leaves)
    delivered = []
    root_messages = []
    for node in leaves:
        message = AssemblyEnvelope(epoch, packet.digest, digest, node.address,
                                   _extract(packet, node.modality))
        parent = CubeAddress(node.address.path[:-1])
        if parent == ROOT:
            root_messages.append(message)
        else:
            barrier = barriers[parent]
            barrier.accept(message)
            delivered.append(message.source)
            (feature,) = barrier.finish()
            root_messages.append(AssemblyEnvelope(epoch, packet.digest, digest, parent, feature))
    rng.shuffle(root_messages)
    for message in root_messages:
        barriers[ROOT].accept(message)
        delivered.append(message.source)
    output = _fuse(barriers[ROOT].finish())
    return AssemblyOutcome(arm, epoch, packet.digest, digest, output, primitive,
                           coordination, nodes, expansions, depth, len(delivered), tuple(delivered), None)
