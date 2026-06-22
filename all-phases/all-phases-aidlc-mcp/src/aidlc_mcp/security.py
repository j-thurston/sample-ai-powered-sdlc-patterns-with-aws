"""Security helpers — path traversal prevention, input sanitization."""

import re
from pathlib import Path

def validate_project_path(path: str, must_exist: bool = True) -> str:
    if not path or not isinstance(path, str):
        raise ValueError("projectPath must be a non-empty string")
    if '..' in Path(path).parts:
        raise ValueError("projectPath must not contain '..' path traversal")
    resolved = str(Path(path).resolve())
    if must_exist:
        import os
        if not os.path.exists(resolved):
            raise ValueError(f"projectPath does not exist: {resolved}")
        if not os.path.isdir(resolved):
            raise ValueError(f"projectPath is not a directory: {resolved}")
    return resolved

def sanitize_use_case(text: str, max_length: int = 1000) -> tuple[str, bool]:
    if not isinstance(text, str):
        return ('', False)
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text).strip()
    was_truncated = len(cleaned) > max_length
    return (cleaned[:max_length], was_truncated)

def validate_required_string(args: dict, key: str) -> str:
    val = args.get(key)
    if not val or not isinstance(val, str):
        raise ValueError(f"'{key}' must be a non-empty string")
    return val

def validate_dest_path(dest: Path, project_root: Path):
    """Ensure destination is within project root and not a symlink."""
    if dest.is_symlink():
        raise ValueError(f"Destination is a symlink (rejected): {dest}")
    resolved = dest.resolve()
    if not str(resolved).startswith(str(project_root.resolve())):
        raise ValueError(f"Destination escapes project root: {resolved}")
    return resolved
