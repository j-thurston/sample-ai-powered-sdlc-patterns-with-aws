"""Integration tools: aidlc_integrate_code, aidlc_rollback."""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from mcp.types import TextContent

from ..security import validate_project_path, validate_dest_path
from ..state import StateManager, append_event


async def aidlc_integrate_code(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    dry_run = args.get("dryRun", False)
    targets = args.get("targets")

    sm = StateManager(project_path)
    project_root = Path(project_path).resolve()
    staging = sm.aidlc_path / "staging"

    if not staging.exists() or not any(staging.iterdir()):
        return [TextContent(type="text", text="No files in staging/ to integrate.")]

    # Collect operations
    operations = []
    for f in staging.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(staging)
        if targets and str(rel) not in targets and f.name not in targets:
            continue
        dest = project_root / rel
        action = "modify" if dest.exists() else "create"
        operations.append({"source": str(f), "destination": str(dest), "relative": str(rel), "action": action})

    if not operations:
        return [TextContent(type="text", text="No matching files to integrate.")]

    rollback_id = f"rb-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

    if dry_run:
        lines = [f"  {op['action'].upper()}: {op['relative']}" for op in operations]
        return [TextContent(type="text", text=f"🔍 **Dry run** ({len(operations)} files):\n" + "\n".join(lines) + f"\n\nRollback ID: {rollback_id}")]

    # Execute integration
    backup_path = sm.aidlc_path / "backups" / rollback_id
    backup_path.mkdir(parents=True)

    for op in operations:
        dest = Path(op["destination"])
        validate_dest_path(dest, project_root)
        # Backup existing
        if dest.exists():
            backup_file = backup_path / op["relative"]
            backup_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, backup_file)
        # Copy new
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(op["source"], dest)

    # Write rollback manifest
    (backup_path / "manifest.json").write_text(json.dumps({"rollback_id": rollback_id, "operations": operations, "timestamp": datetime.now(timezone.utc).isoformat()}, indent=2))
    append_event(sm.aidlc_path, "integration", details={"rollback_id": rollback_id, "files": len(operations)})

    lines = [f"  {op['action'].upper()}: {op['relative']}" for op in operations]
    return [TextContent(type="text", text=f"✅ **Integrated {len(operations)} files**\n" + "\n".join(lines) + f"\n\nRollback ID: {rollback_id}")]


async def aidlc_rollback(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    rollback_id = args.get("rollbackId", "latest")

    sm = StateManager(project_path)
    project_root = Path(project_path).resolve()
    backups_dir = sm.aidlc_path / "backups"

    if rollback_id == "latest":
        dirs = sorted([d for d in backups_dir.iterdir() if d.is_dir() and d.name.startswith("rb-")])
        if not dirs:
            raise ValueError("No backups available to rollback.")
        rollback_id = dirs[-1].name

    backup_path = backups_dir / rollback_id
    manifest_file = backup_path / "manifest.json"
    if not manifest_file.exists():
        raise ValueError(f"Rollback manifest not found for: {rollback_id}")

    manifest = json.loads(manifest_file.read_text())
    restored, removed = [], []

    for op in manifest["operations"]:
        dest = Path(op["destination"])
        backup_file = backup_path / op["relative"]

        if backup_file.exists():
            shutil.copy2(backup_file, dest)
            restored.append(op["relative"])
        elif op["action"] == "create" and dest.exists():
            dest.unlink()
            removed.append(op["relative"])

    append_event(sm.aidlc_path, "rollback", details={"rollback_id": rollback_id, "restored": len(restored), "removed": len(removed)})

    lines = [f"  RESTORED: {f}" for f in restored] + [f"  REMOVED: {f}" for f in removed]
    return [TextContent(type="text", text=f"✅ **Rolled back** ({rollback_id})\n" + "\n".join(lines))]
