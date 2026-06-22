"""Phase engine — validates transitions, computes next phase."""

from ..state.models import Manifest, PhaseState
from .sequences import SCOPE_PHASES, GATE_PHASES


class TransitionError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


class PhaseEngine:
    def validate_transition(self, manifest: Manifest, state: PhaseState, target_phase: str, target_status: str):
        """Validate a phase transition. Raises TransitionError on failure."""
        allowed = manifest.phases

        # Gate check: can't complete a phase if gate is pending
        if state.pending_gate and target_status == "completed":
            raise TransitionError("GATE_PENDING", f"Cannot advance: approval gate '{state.pending_gate.title}' is unresolved")

        # Skip check
        if target_phase not in allowed and target_status != "skipped":
            raise TransitionError("PHASE_SKIP_NOT_ALLOWED", f"Phase '{target_phase}' not in scope '{manifest.scope}'")

        # Order check for in_progress transitions
        if target_status == "in_progress" and target_phase in allowed:
            target_idx = allowed.index(target_phase)
            if state.current_phase in allowed:
                current_idx = allowed.index(state.current_phase)
                # Allow same phase (re-enter) or next phase
                if target_idx > current_idx + 1:
                    skipped = allowed[current_idx + 1:target_idx]
                    uncompleted = [p for p in skipped if p not in state.completed_phases]
                    if uncompleted:
                        raise TransitionError("INVALID_TRANSITION", f"Cannot jump to '{target_phase}' without completing: {', '.join(uncompleted)}")

    def next_phase(self, manifest: Manifest, state: PhaseState) -> str | None:
        """Get the next phase to work on."""
        allowed = manifest.phases
        if state.current_phase not in allowed:
            return allowed[0] if allowed else None

        idx = allowed.index(state.current_phase)
        if state.status == "completed" or state.status == "skipped":
            return allowed[idx + 1] if idx + 1 < len(allowed) else None
        return state.current_phase  # Still in progress

    def is_gate_required(self, manifest: Manifest, phase: str) -> bool:
        gates = GATE_PHASES.get(manifest.scope, [])
        return phase in gates
