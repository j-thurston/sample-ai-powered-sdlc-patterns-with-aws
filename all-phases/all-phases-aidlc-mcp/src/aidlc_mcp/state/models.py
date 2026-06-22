"""State data models."""

from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Gate:
    gate_id: str
    phase: str
    title: str
    deliverables: list[str] = field(default_factory=list)
    proposed_actions: list[str] = field(default_factory=list)
    requested_at: str = field(default_factory=_now)


@dataclass
class Manifest:
    feature_id: str
    project_type: str  # "greenfield" | "brownfield"
    languages: list[str] = field(default_factory=list)
    frameworks: list[str] = field(default_factory=list)
    scope: str = "standard"
    phases: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=_now)
    workflows_v2_detected: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Manifest":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class PhaseState:
    current_phase: str = "analyze"
    status: str = "in_progress"  # "in_progress" | "completed" | "skipped"
    pending_gate: Optional[Gate] = None
    completed_phases: list[str] = field(default_factory=list)
    last_updated: str = field(default_factory=_now)

    def to_dict(self) -> dict:
        d = asdict(self)
        if self.pending_gate is None:
            d["pending_gate"] = None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "PhaseState":
        gate_data = d.get("pending_gate")
        gate = Gate(**gate_data) if gate_data else None
        return cls(
            current_phase=d.get("current_phase", "analyze"),
            status=d.get("status", "in_progress"),
            pending_gate=gate,
            completed_phases=d.get("completed_phases", []),
            last_updated=d.get("last_updated", _now()),
        )


@dataclass
class HistoryEvent:
    timestamp: str
    event_type: str  # "phase_transition" | "gate_requested" | "gate_resolved" | "integration" | "rollback"
    phase: Optional[str] = None
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)
