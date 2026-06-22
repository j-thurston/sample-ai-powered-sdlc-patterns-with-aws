"""Phase instructions tool: aidlc_phase_instructions."""

import json
from mcp.types import TextContent

from ..security import validate_project_path, validate_required_string
from ..state import StateManager
from ..phases.sequences import VALID_PHASES, GATE_PHASES
from ..prompts.phases import PHASE_TEMPLATES
from ..prompts.context import build_context


async def aidlc_phase_instructions(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    phase = validate_required_string(args, "phase")

    if phase not in VALID_PHASES:
        raise ValueError(f"phase must be one of: {', '.join(sorted(VALID_PHASES))}")

    sm = StateManager(project_path)
    manifest = sm.read_manifest()
    if not manifest:
        raise ValueError("No AI-DLC project found. Use aidlc_init first.")

    # Check if Blocks are available
    blocks_available = False
    try:
        pkg_json = (sm.project_path / "package.json")
        if pkg_json.exists():
            data = json.loads(pkg_json.read_text())
            all_deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            blocks_available = any(k.startswith("@aws-blocks/") for k in all_deps)
    except Exception:
        pass

    ctx = build_context(manifest, blocks_available)
    template = PHASE_TEMPLATES.get(phase)
    if not template:
        raise ValueError(f"No instructions available for phase '{phase}'")

    # Interpolate instructions
    instructions = template["instructions"].format_map(ctx)
    gate_required = phase in GATE_PHASES.get(manifest.scope, [])

    # Deferral mode: abbreviated output
    if manifest.workflows_v2_detected:
        return [TextContent(type="text", text=json.dumps({
            "phase": phase,
            "objective": template["objective"],
            "tools": template["tools"],
            "requiredOutputs": template["required_outputs"],
            "context": ctx,
            "mode": "deferral",
        }, indent=2))]

    return [TextContent(type="text", text=json.dumps({
        "phase": phase,
        "objective": template["objective"],
        "instructions": instructions,
        "requiredOutputs": template["required_outputs"],
        "qualityCriteria": template["quality_criteria"],
        "toolsToUse": template["tools"],
        "maxClarificationRounds": 1,
        "gateRequired": gate_required,
        "context": ctx,
    }, indent=2))]
