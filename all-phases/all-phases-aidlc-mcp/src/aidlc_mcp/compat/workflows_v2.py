"""Workflows 2.0 detection and deferral mode."""

from pathlib import Path

V2_INDICATORS = [".kiro/hooks", ".claude", ".codex", ".aidlc/v2"]


def detect_v2(project_path: str) -> bool:
    p = Path(project_path)
    # Check project-local indicators
    if any((p / indicator).exists() for indicator in V2_INDICATORS):
        return True
    # Check global ~/.kiro/hooks (global install)
    global_hooks = Path.home() / ".kiro" / "hooks"
    return global_hooks.exists() and any(global_hooks.iterdir())
