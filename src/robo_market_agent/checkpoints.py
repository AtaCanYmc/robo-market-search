"""Opt-in, local checkpoints for completed planning stages, excluding market data."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import TYPE_CHECKING, Iterator, Literal, Optional

from pydantic import BaseModel, ConfigDict, model_validator

from robo_market_agent.models.agent_models import BOM, CompatibilityReport, ProjectRequirements
from robo_market_agent.prompts import get_prompt
from robo_market_service.circuit import CircuitSpec

if TYPE_CHECKING:
    from robo_market_agent.providers.base import BaseLLMProvider


class CheckpointError(ValueError):
    """A checkpoint is unavailable, incompatible, corrupt or already in use."""


class PlanningSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal[1] = 1
    fingerprint: str
    requirements: Optional[ProjectRequirements] = None
    bom: Optional[BOM] = None
    compatibility: Optional[CompatibilityReport] = None

    @model_validator(mode="after")
    def validate_progress(self) -> PlanningSnapshot:
        if (self.bom is not None and self.requirements is None) or (self.compatibility is not None and self.bom is None):
            raise ValueError("Checkpoint stages must form a completed prefix")
        return self


def planning_fingerprint(description: str, provider: BaseLLMProvider, circuit: Optional[CircuitSpec] = None) -> str:
    """Hash explicit planning inputs; never serialize a provider's credential state."""
    identity = {
        "description": description,
        "circuit": asdict(circuit) if circuit else None,
        "provider": type(provider).__module__ + "." + type(provider).__qualname__,
        "options": {name: getattr(provider, name, None) for name in ("model_name", "base_url", "host", "temperature")},
        "schemas": [model.model_json_schema() for model in (ProjectRequirements, BOM, CompatibilityReport)],
        "prompts": {
            name: get_prompt(name)
            for name in ("system.txt", "understand_project.txt", "generate_bom.txt", "compatibility_check.txt")
        },
    }
    return sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


class PlanningCheckpoint:
    def __init__(self, path: Path, fingerprint: str, *, resume: bool) -> None:
        self.path = path
        if resume:
            try:
                self.snapshot = PlanningSnapshot.model_validate_json(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise CheckpointError("Checkpoint cannot be read or has an invalid schema") from exc
            if self.snapshot.fingerprint != fingerprint:
                raise CheckpointError("Checkpoint project, provider, model or planning contract differs")
        else:
            if path.exists():
                raise CheckpointError("Checkpoint already exists; use resume or a new path")
            self.snapshot = PlanningSnapshot(fingerprint=fingerprint)
            self.save()

    def save(self) -> None:
        """Replace only after a complete, fsynced write; keep the previous stage on error."""
        temporary: Optional[str] = None
        try:
            fd, temporary = tempfile.mkstemp(prefix="." + self.path.name + ".", dir=self.path.parent)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(self.snapshot.model_dump_json(indent=2))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
        except OSError as exc:
            raise CheckpointError("Checkpoint could not be saved") from exc
        finally:
            if temporary is not None:
                Path(temporary).unlink(missing_ok=True)


@contextmanager
def open_checkpoint(path: Path, fingerprint: str, *, resume: bool) -> Iterator[PlanningCheckpoint]:
    """Hold a nonblocking OS lock for this run; a crashed process releases it."""
    path = path.expanduser().absolute()
    if resume and not path.is_file():
        raise CheckpointError("Checkpoint does not exist")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        lock_fd = os.open(str(path) + ".lock", os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    except OSError as exc:
        raise CheckpointError("Checkpoint directory or lock is unavailable") from exc
    with os.fdopen(lock_fd, "r+b") as handle:
        try:
            if sys.platform == "win32":
                import msvcrt

                if not handle.read(1):
                    handle.write(b"0")
                    handle.flush()
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise CheckpointError("Checkpoint is already in use") from exc
        try:
            yield PlanningCheckpoint(path, fingerprint, resume=resume)
        finally:
            if sys.platform == "win32":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
