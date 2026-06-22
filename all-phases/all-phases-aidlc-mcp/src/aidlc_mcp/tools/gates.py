"""Approval gate tools: aidlc_request_approval, aidlc_resolve_approval."""

from datetime import datetime, timezone
from mcp.types import TextContent

from ..security import validate_project_path, validate_required_string
from ..state import StateManager, Gate, append_event


async def aidlc_request_approval(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    phase = validate_required_string(args, "phase")
    title = validate_required_string(args, "title")
    deliverables = args.get("deliverables", [])
    proposed_actions = args.get("proposedActions", [])

    if not isinstance(deliverables, list):
        raise ValueError("deliverables must be a list")
    if not isinstance(proposed_actions, list):
        raise ValueError("proposedActions must be a list")

    sm = StateManager(project_path)
    state = sm.read_state()
    if not state:
        raise ValueError("No AI-DLC project found.")

    if state.pending_gate:
        raise ValueError(f"Gate already pending: {state.pending_gate.title}")

    gate_id = f"gate-{phase}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}"
    gate = Gate(gate_id=gate_id, phase=phase, title=title, deliverables=deliverables, proposed_actions=proposed_actions)

    state.pending_gate = gate
    sm.write_state(state)
    append_event(sm.aidlc_path, "gate_requested", phase=phase, details={"gate_id": gate_id, "title": title})

    deliverables_text = "\n".join(f"  - {d}" for d in deliverables)
    actions_text = "\n".join(f"  - {a}" for a in proposed_actions)

    return [TextContent(type="text", text=f"""⛔ **Approval Required: {title}**

Gate ID: {gate_id}
Phase: {phase}

**Deliverables:**
{deliverables_text}

**Proposed Next Actions:**
{actions_text}

⏳ WAITING FOR HUMAN APPROVAL. Use `aidlc_resolve_approval` with resolution: approved | rejected | approved_with_notes""")]


async def aidlc_resolve_approval(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    resolution = validate_required_string(args, "resolution")
    feedback = args.get("feedback", "")

    if resolution not in ("approved", "rejected", "approved_with_notes"):
        raise ValueError("resolution must be: approved, rejected, or approved_with_notes")

    sm = StateManager(project_path)
    state = sm.read_state()
    if not state:
        raise ValueError("No AI-DLC project found.")
    if not state.pending_gate:
        raise ValueError("No pending gate to resolve.")

    gate_id = state.pending_gate.gate_id
    phase = state.pending_gate.phase

    # Clear gate
    state.pending_gate = None
    if resolution == "rejected":
        state.status = "in_progress"  # Stay in current phase
    sm.write_state(state)

    append_event(sm.aidlc_path, "gate_resolved", phase=phase, details={"gate_id": gate_id, "resolution": resolution, "feedback": feedback})

    if resolution == "rejected":
        return [TextContent(type="text", text=f"🔄 Gate **rejected**. Returning to phase '{phase}' with feedback:\n\n{feedback}")]

    return [TextContent(type="text", text=f"✅ Gate **{resolution}**. Phase '{phase}' unblocked. Use `aidlc_set_phase_status` to advance.")]
