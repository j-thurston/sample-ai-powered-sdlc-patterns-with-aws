"""Adaptive scope detection from intent + project signals."""

FIX_KEYWORDS = ["fix", "typo", "bug", "patch", "hotfix", "config change", "rename", "bump version", "update dep"]
FULL_KEYWORDS = ["new project", "rebuild", "rewrite", "major", "from scratch", "full", "greenfield"]


def detect_scope(intent: str, is_greenfield: bool) -> str:
    """Detect scope: fix | small | standard | full."""
    intent_lower = intent.lower()

    if any(k in intent_lower for k in FIX_KEYWORDS) and not is_greenfield:
        return "fix"

    if is_greenfield:
        return "full"

    if any(k in intent_lower for k in FULL_KEYWORDS):
        return "full"

    # Heuristic: short intent = small change, longer = standard
    if len(intent.split()) < 15:
        return "small"
    return "standard"
