"""Verification tools: aidlc_verify, aidlc_diff_summary."""

import json
import os
from pathlib import Path
from mcp.types import TextContent

from ..security import validate_project_path
from ..state import StateManager, read_history


def _check_structure(project_path: Path, manifest) -> dict:
    """Check expected directories exist."""
    expected = ["src"] if manifest.project_type == "greenfield" else []
    missing = [d for d in expected if not (project_path / d).exists()]
    return {"check": "structure", "passed": len(missing) == 0, "details": f"Missing dirs: {missing}" if missing else "OK"}


def _check_tests_exist(project_path: Path, manifest) -> dict:
    """Check that test files exist."""
    test_dirs = ["tests", "test", "__tests__", "spec"]
    has_tests = any((project_path / d).exists() for d in test_dirs)
    return {"check": "tests-exist", "passed": has_tests, "details": "OK" if has_tests else "No test directory found", "suggestion": "Create a tests/ directory"}


def _check_artifacts_complete(aidlc_path: Path, manifest) -> dict:
    """Check required phase artifacts exist."""
    art_dir = aidlc_path / "artifacts"
    if not art_dir.exists():
        return {"check": "artifacts-complete", "passed": False, "details": "No artifacts directory"}
    count = len(list(art_dir.glob("*.md")))
    return {"check": "artifacts-complete", "passed": count > 0, "details": f"{count} artifacts found"}


CHECKS = {
    "structure": _check_structure,
    "tests-exist": _check_tests_exist,
}


async def aidlc_verify(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])
    checks = args.get("checks", ["all"])

    sm = StateManager(project_path)
    manifest = sm.read_manifest()
    if not manifest:
        raise ValueError("No AI-DLC project found.")

    results = []
    p = Path(project_path)

    if "all" in checks or "structure" in checks:
        results.append(_check_structure(p, manifest))
    if "all" in checks or "tests-exist" in checks:
        results.append(_check_tests_exist(p, manifest))
    if "all" in checks or "artifacts-complete" in checks:
        results.append(_check_artifacts_complete(sm.aidlc_path, manifest))

    passed = all(r["passed"] for r in results)
    blockers = [r for r in results if not r["passed"]]

    return [TextContent(type="text", text=json.dumps({"passed": passed, "results": results, "blockers": blockers}, indent=2))]


async def aidlc_diff_summary(args: dict) -> list[TextContent]:
    project_path = validate_project_path(args["projectPath"])

    sm = StateManager(project_path)
    staging = sm.aidlc_path / "staging"

    created = []
    if staging.exists():
        for f in staging.rglob("*"):
            if f.is_file():
                lines = len(f.read_text().splitlines()) if f.suffix in ('.py', '.ts', '.js', '.md') else 0
                created.append({"path": str(f.relative_to(staging)), "lines": lines})

    return [TextContent(type="text", text=json.dumps({
        "created": created,
        "modified": [],
        "deleted": [],
        "totalFiles": len(created),
        "totalLinesAdded": sum(c["lines"] for c in created),
    }, indent=2))]
