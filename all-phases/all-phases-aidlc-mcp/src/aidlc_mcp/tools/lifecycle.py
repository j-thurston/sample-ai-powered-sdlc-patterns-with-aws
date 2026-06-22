"""Lifecycle tools: aidlc_init, aidlc_next, aidlc_set_phase_status, aidlc_update_project_plan."""

from pathlib import Path
from mcp.types import TextContent

from ..security import validate_project_path, sanitize_use_case, validate_required_string
from ..state import StateManager, Manifest, PhaseState, append_event, migrate_v1
from ..detection.project import detect_project_type, detect_languages, detect_frameworks
from ..detection.scope import detect_scope
from ..phases.sequences import SCOPE_PHASES, VALID_PHASES, VALID_STATUSES
from ..phases.engine import PhaseEngine, TransitionError

engine = PhaseEngine()


async def aidlc_init(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"], must_exist=False)
    intent, truncated = sanitize_use_case(validate_required_string(args, "intent"))

    # Ensure directory exists
    Path(project_path).mkdir(parents=True, exist_ok=True)

    sm = StateManager(project_path)

    # Check for v1 migration
    if sm.has_v1_state() and not sm.read_manifest():
        manifest, state = migrate_v1(sm)
        return [TextContent(type="text", text=f"✅ **Migrated v1 project to v2**\n\nPhase: {state.current_phase}\nScope: {manifest.scope}\nFeature: {manifest.feature_id}")]

    # Fresh init
    project_type = detect_project_type(project_path)
    languages = detect_languages(project_path)
    frameworks = detect_frameworks(project_path)
    scope = detect_scope(intent, project_type == "greenfield")
    phases = SCOPE_PHASES[scope]

    feature_id = intent.lower().replace(" ", "-")[:50]
    # Check for v2 harness
    from ..compat.workflows_v2 import detect_v2
    v2_detected = detect_v2(project_path)

    manifest = Manifest(
        feature_id=feature_id,
        project_type=project_type,
        languages=languages,
        frameworks=frameworks,
        scope=scope,
        phases=phases,
        workflows_v2_detected=v2_detected,
    )

    state = PhaseState(current_phase=phases[0], status="in_progress", completed_phases=[])

    sm.ensure_workspace(feature_id)
    sm.write_manifest(manifest)
    sm.write_state(state)
    append_event(sm.aidlc_path, "phase_transition", phase=phases[0], details={"action": "init", "scope": scope})

    warn = "\n\n⚠️ Use case truncated to 1000 chars." if truncated else ""
    v2_note = "\n\n🔗 Workflows 2.0 detected — running in deferral mode." if v2_detected else ""

    return [TextContent(type="text", text=f"""✅ **AI-DLC Project Initialized**

Project: {project_type}
Languages: {', '.join(languages)}
Frameworks: {', '.join(frameworks) or 'none detected'}
Scope: {scope}
Phases: {' → '.join(phases)}
Feature: {feature_id}

Use `aidlc_next` to continue.{v2_note}{warn}""")]


async def aidlc_next(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    sm = StateManager(project_path)

    manifest = sm.read_manifest()
    if not manifest:
        return [TextContent(type="text", text="No AI-DLC project found. Use `aidlc_init` to initialize.")]

    state = sm.read_state()
    if not state:
        return [TextContent(type="text", text="No state found. Use `aidlc_init` to initialize.")]

    next_ph = engine.next_phase(manifest, state)
    remaining = [p for p in manifest.phases if p not in state.completed_phases and p != state.current_phase]

    gate_info = ""
    if state.pending_gate:
        gate_info = f"\n⛔ **Gate blocking:** {state.pending_gate.title} (requested {state.pending_gate.requested_at})"

    # Deferral mode
    if manifest.workflows_v2_detected:
        return [TextContent(type="text", text=f"""📍 **Project Status** (deferral mode — Workflows 2.0 drives sequencing)

Phase: {state.current_phase}
Status: {state.status}
Completed: {', '.join(state.completed_phases) or 'none'}
Scope: {manifest.scope}{gate_info}""")]

    next_text = f"\nNext: `aidlc_phase_instructions` with phase=\"{next_ph}\"" if next_ph else "\n✅ All phases complete!"

    return [TextContent(type="text", text=f"""📍 **Project Status**

Phase: {state.current_phase}
Status: {state.status}
Completed: {', '.join(state.completed_phases) or 'none'}
Remaining: {', '.join(remaining) or 'none'}
Scope: {manifest.scope}{gate_info}{next_text}""")]


async def aidlc_set_phase_status(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    phase = validate_required_string(args, "phase")
    status = validate_required_string(args, "status")

    if phase not in VALID_PHASES:
        raise ValueError(f"phase must be one of: {', '.join(sorted(VALID_PHASES))}")
    if status not in VALID_STATUSES:
        raise ValueError(f"status must be one of: {', '.join(VALID_STATUSES)}")

    sm = StateManager(project_path)
    manifest = sm.read_manifest()
    state = sm.read_state()
    if not manifest or not state:
        raise ValueError("No AI-DLC project found. Use aidlc_init first.")

    # Validate transition
    try:
        engine.validate_transition(manifest, state, phase, status)
    except TransitionError as e:
        return [TextContent(type="text", text=f"❌ **{e.code}**: {e}")]

    # Apply transition
    old_phase = state.current_phase
    state.current_phase = phase
    state.status = status
    if status == "completed" and phase not in state.completed_phases:
        state.completed_phases.append(phase)

    sm.write_state(state)
    append_event(sm.aidlc_path, "phase_transition", phase=phase, details={"status": status, "from": old_phase})

    gate_note = ""
    if engine.is_gate_required(manifest, phase) and status == "completed":
        gate_note = "\n\n💡 This phase has an approval gate. Use `aidlc_request_approval` before advancing."

    return [TextContent(type="text", text=f"✅ Phase **{phase}** → {status}{gate_note}")]


async def aidlc_update_project_plan(args: dict) -> list[TextContent]:
    plan_file = validate_required_string(args, "planFile")
    updates = validate_required_string(args, "updates")
    title = validate_required_string(args, "title")

    path = Path(plan_file)
    if '..' in path.parts:
        raise ValueError("planFile must not contain '..' path traversal")
    if not path.exists():
        raise ValueError(f"planFile does not exist: {path}")

    content = path.read_text()
    updated = f"{content}\n\n## {title}\n\n{updates}"
    path.write_text(updated)

    return [TextContent(type="text", text=f"✅ Plan updated: {plan_file}")]
