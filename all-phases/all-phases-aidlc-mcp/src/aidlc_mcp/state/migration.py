"""Migrate v1 current_phase.json to v2 manifest + state."""

import shutil
from pathlib import Path
from .models import Manifest, PhaseState, _now
from .manager import StateManager
from .history import append_event

V1_TO_V2_PHASE = {
    "discovery-0.1": "analyze",
    "discovery-0.1-ready": "analyze",
    "inception-1.1": "plan",
    "inception-1.1-ready": "plan",
    "inception-1.2": "plan",
    "inception-1.2-ready": "plan",
    "construction-2.1": "design",
    "construction-2.1-ready": "design",
    "construction-2.2": "build",
    "construction-2.2-ready": "build",
    "construction-2.3": "deploy",
    "construction-2.3-ready": "deploy",
    "discovery-0.1-lite": "analyze",
    "inception-1.1-lite": "plan",
    "construction-2.2-lite": "build",
    "operations-3.1": "verify",
    "deployment-2.3-lite": "deploy",
}


def migrate_v1(sm: StateManager) -> tuple[Manifest, PhaseState]:
    """Migrate v1 state, backup original, return new manifest + state."""
    v1 = sm.read_v1_state()
    if not v1:
        raise ValueError("No v1 state found to migrate")

    old_phase = v1.get("currentPhase", "")
    new_phase = V1_TO_V2_PHASE.get(old_phase, "analyze")
    feature_id = v1.get("feature", "default")
    is_ready = old_phase.endswith("-ready")

    from ..phases.sequences import SCOPE_PHASES
    manifest = Manifest(
        feature_id=feature_id,
        project_type="brownfield",
        scope="standard",
        phases=SCOPE_PHASES["standard"],
        created_at=_now(),
    )

    completed = []
    phases_order = manifest.phases
    if new_phase in phases_order:
        idx = phases_order.index(new_phase)
        completed = phases_order[:idx] if not is_ready else phases_order[:idx + 1]

    state = PhaseState(
        current_phase=new_phase,
        status="completed" if is_ready else "in_progress",
        completed_phases=completed,
    )

    # Backup v1 file
    v1_file = sm.aidlc_path / "current_phase.json"
    backup = sm.aidlc_path / "current_phase.json.v1backup"
    shutil.copy2(v1_file, backup)

    sm.write_manifest(manifest)
    sm.write_state(state)
    append_event(sm.aidlc_path, "migration", details={"from": old_phase, "to": new_phase, "v1_backup": str(backup)})
    return manifest, state
