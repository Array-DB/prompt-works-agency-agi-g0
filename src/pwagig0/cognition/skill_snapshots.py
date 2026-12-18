"""M10 immutable, content-addressed M9 research skill snapshots.

A trusted local directory and an externally retained SHA-256 pin are
required. Each load replays admission and lineage, never deserializes code.
No mutable HEAD, database, automatic promotion or authenticated reviewer.
"""
from __future__ import annotations

from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import tempfile

from .configuration import _canonical, _digest
from .skill_first import (
    Budget, Goal, Meter, Recipe, ReviewApproval, SkillCandidate,
    VerifiedSkillLibrary, audit_candidate,
)

SCHEMA = "tcna-m10-skill-snapshot@1"
MAX_BYTES = 512 * 1024


def _encode(library: VerifiedSkillLibrary) -> bytes:
    return _canonical({"schema": SCHEMA, "library_digest": library.digest,
                       "sealed": library.sealed,
                       "records": [asdict(r) for r in library.records]}).encode("ascii")


def _restore(raw: bytes, *, for_development: bool) -> VerifiedSkillLibrary:
    if len(raw) > MAX_BYTES:
        raise ValueError("Skill snapshot exceeds size limit")
    try:
        obj = json.loads(raw)
        if (type(obj) is not dict or set(obj) != {"schema", "library_digest", "sealed", "records"}
                or obj["schema"] != SCHEMA or type(obj["sealed"]) is not bool
                or type(obj["records"]) is not list or len(obj["records"]) > 32
                or _canonical(obj).encode("ascii") != raw):
            raise ValueError("Invalid canonical snapshot")
        _digest(obj["library_digest"])
        if for_development and obj["sealed"]:
            raise ValueError("Sealed snapshot cannot reopen for acquisition")
        library = VerifiedSkillLibrary()
        meter = Meter(Budget(max_work=100000))
        for stored in obj["records"]:
            c = stored["candidate"]
            candidate = SkillCandidate(Goal(c["goal"]), Recipe(tuple(c["recipe"]["operations"])),
                                       tuple(c["aliases"]), c["schema"])
            approval = ReviewApproval(**stored["approval"])
            # Stored pass flags are untrusted; replay the M9 verifier and review binding.
            audit = audit_candidate(candidate, meter)
            record = library.admit(candidate, audit, approval, meter)
            if _canonical(asdict(record)) != _canonical(stored):
                raise ValueError("Skill record or lineage mismatch")
        if library.digest != obj["library_digest"]:
            raise ValueError("Library digest mismatch")
        if obj["sealed"] or not for_development:
            library.freeze()
        return library
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, UnicodeError) as exc:
        raise ValueError("Invalid or unverifiable skill snapshot") from exc


class SkillSnapshotStore:
    """Exclusive atomic publication, immutable files, replay on every read.

    The caller controls the trusted directory and keeps the returned pin.
    A newly constructed process cannot silently select a different revision.
    """
    def __init__(self, directory: str | os.PathLike):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        if self.directory.is_symlink() or not self.directory.is_dir():
            raise ValueError("Trusted real snapshot directory required")

    def _path(self, pin: str) -> Path:
        _digest(pin)
        return self.directory / (pin + ".json")

    def _read(self, pin: str) -> bytes:
        path = self._path(pin)
        try:
            if path.is_symlink():
                raise ValueError("Snapshot symlink refused")
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
            with os.fdopen(fd, "rb") as file:
                info = os.fstat(file.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
                    raise ValueError("Invalid snapshot file")
                raw = file.read(MAX_BYTES + 1)
        except OSError as exc:
            raise ValueError("Snapshot unavailable") from exc
        if len(raw) > MAX_BYTES or sha256(raw).hexdigest() != pin:
            raise ValueError("Externally pinned snapshot hash mismatch")
        return raw

    def save(self, library: VerifiedSkillLibrary) -> str:
        if type(library) is not VerifiedSkillLibrary:
            raise ValueError("Verified M9 library required")
        raw = _encode(library)
        _restore(raw, for_development=False)
        pin = sha256(raw).hexdigest()
        target = self._path(pin)
        # Flush a temporary complete object and atomically link it into place.
        # link never replaces an existing path, including a symlink.
        fd, tmp = tempfile.mkstemp(prefix=".m10-", dir=self.directory)
        try:
            with os.fdopen(fd, "wb") as file:
                file.write(raw)
                file.flush()
                os.fsync(file.fileno())
            try:
                os.link(tmp, target)
            except FileExistsError:
                if self._read(pin) != raw:
                    raise ValueError("Existing snapshot is inconsistent")
            # Best-effort directory durability on supported POSIX filesystems.
            if hasattr(os, "O_DIRECTORY"):
                directory_fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
        finally:
            os.unlink(tmp)
        return pin

    def load(self, pin: str, *, for_development: bool = False) -> VerifiedSkillLibrary:
        if type(for_development) is not bool:
            raise ValueError("Explicit development mode required")
        return _restore(self._read(pin), for_development=for_development)
