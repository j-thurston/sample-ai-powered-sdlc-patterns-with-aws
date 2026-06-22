"""State manager — CRUD for manifest.json + state.json with atomic writes."""

import json
import os
from pathlib import Path
from .models import Manifest, PhaseState, _now


class StateManager:
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.aidlc_path = self.project_path / ".aidlc"

    def _write_atomic(self, path: Path, data: dict):
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2))
        tmp.replace(path)

    def ensure_workspace(self, feature_id: str):
        self.aidlc_path.mkdir(exist_ok=True)
        (self.aidlc_path / "artifacts").mkdir(exist_ok=True)
        (self.aidlc_path / "decisions").mkdir(exist_ok=True)
        (self.aidlc_path / "staging").mkdir(exist_ok=True)
        (self.aidlc_path / "backups").mkdir(exist_ok=True)

    # --- Manifest ---
    def read_manifest(self) -> Manifest | None:
        f = self.aidlc_path / "manifest.json"
        if not f.exists():
            return None
        return Manifest.from_dict(json.loads(f.read_text()))

    def write_manifest(self, manifest: Manifest):
        self.aidlc_path.mkdir(exist_ok=True)
        self._write_atomic(self.aidlc_path / "manifest.json", manifest.to_dict())

    # --- Phase State ---
    def read_state(self) -> PhaseState | None:
        f = self.aidlc_path / "state.json"
        if not f.exists():
            return None
        return PhaseState.from_dict(json.loads(f.read_text()))

    def write_state(self, state: PhaseState):
        state.last_updated = _now()
        self._write_atomic(self.aidlc_path / "state.json", state.to_dict())

    # --- Convenience ---
    def has_v1_state(self) -> bool:
        return (self.aidlc_path / "current_phase.json").exists()

    def read_v1_state(self) -> dict | None:
        f = self.aidlc_path / "current_phase.json"
        if not f.exists():
            return None
        try:
            return json.loads(f.read_text())
        except (json.JSONDecodeError, IOError):
            return None
