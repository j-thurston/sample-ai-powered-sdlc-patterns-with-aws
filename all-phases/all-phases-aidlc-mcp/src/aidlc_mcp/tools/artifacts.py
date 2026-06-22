"""Artifact & decision tools: write, read, list, record_decision."""

import json
from pathlib import Path
from mcp.types import TextContent

from ..security import validate_project_path, validate_required_string
from ..state import StateManager, append_event
from ..state.models import _now


async def aidlc_write_artifact(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    name = validate_required_string(args, "name")
    content = validate_required_string(args, "content")
    phase = validate_required_string(args, "phase")
    art_type = args.get("type", "notes")

    sm = StateManager(project_path)
    art_dir = sm.aidlc_path / "artifacts"
    art_dir.mkdir(exist_ok=True)

    art_path = art_dir / name
    meta_path = art_dir / f"{Path(name).stem}.meta.json"

    version = 1
    if meta_path.exists():
        old = json.loads(meta_path.read_text())
        version = old.get("version", 0) + 1

    art_path.write_text(content)
    meta = {"phase": phase, "type": art_type, "version": version, "created": _now() if version == 1 else old.get("created", _now()), "updated": _now()}
    meta_path.write_text(json.dumps(meta, indent=2))

    append_event(sm.aidlc_path, "artifact_written", phase=phase, details={"name": name, "type": art_type, "version": version})
    return [TextContent(type="text", text=f"✅ Artifact written: {name} (v{version}, {art_type})")]


async def aidlc_read_artifact(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    name = validate_required_string(args, "name")

    sm = StateManager(project_path)
    art_path = sm.aidlc_path / "artifacts" / name
    meta_path = sm.aidlc_path / "artifacts" / f"{Path(name).stem}.meta.json"

    if not art_path.exists():
        raise ValueError(f"Artifact not found: {name}")

    content = art_path.read_text()
    metadata = json.loads(meta_path.read_text()) if meta_path.exists() else {}

    return [TextContent(type="text", text=json.dumps({"content": content, "metadata": metadata}, indent=2))]


async def aidlc_list_artifacts(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    phase_filter = args.get("phase")
    type_filter = args.get("type")

    sm = StateManager(project_path)
    art_dir = sm.aidlc_path / "artifacts"
    if not art_dir.exists():
        return [TextContent(type="text", text="No artifacts yet.")]

    artifacts = []
    for meta_file in sorted(art_dir.glob("*.meta.json")):
        meta = json.loads(meta_file.read_text())
        if phase_filter and meta.get("phase") != phase_filter:
            continue
        if type_filter and meta.get("type") != type_filter:
            continue
        art_name = meta_file.name.replace(".meta.json", ".md")
        artifacts.append({"name": art_name, **meta})

    if not artifacts:
        return [TextContent(type="text", text="No artifacts match the filter.")]

    lines = [f"- **{a['name']}** (v{a.get('version', 1)}, {a.get('type', '?')}, phase: {a.get('phase', '?')})" for a in artifacts]
    return [TextContent(type="text", text="📄 **Artifacts:**\n" + "\n".join(lines))]


async def aidlc_record_decision(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    title = validate_required_string(args, "title")
    decision = validate_required_string(args, "decision")
    rationale = validate_required_string(args, "rationale")
    alternatives = args.get("alternatives", [])
    phase = args.get("phase", "")

    sm = StateManager(project_path)
    dec_dir = sm.aidlc_path / "decisions"
    dec_dir.mkdir(exist_ok=True)

    existing = sorted(dec_dir.glob("*.md"))
    next_num = len(existing) + 1
    slug = title.lower().replace(" ", "-")[:40]
    filename = f"{next_num:03d}-{slug}.md"

    alt_text = "\n".join(f"- {a}" for a in alternatives) if alternatives else "- None considered"
    content = f"""# {title}

## Decision
{decision}

## Rationale
{rationale}

## Alternatives Considered
{alt_text}

## Context
- Phase: {phase}
- Date: {_now()}
"""
    (dec_dir / filename).write_text(content)
    append_event(sm.aidlc_path, "decision_recorded", phase=phase, details={"title": title, "file": filename})

    return [TextContent(type="text", text=f"✅ Decision recorded: {filename}")]
