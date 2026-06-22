"""Phase sequences and scope-to-phase mappings."""

PHASE_ORDER = ["analyze", "plan", "design", "build", "verify", "integrate", "deploy", "validate"]

SCOPE_PHASES = {
    "fix": ["analyze", "build", "verify", "integrate"],
    "small": ["analyze", "plan", "build", "verify", "integrate"],
    "standard": ["analyze", "plan", "design", "build", "verify", "integrate"],
    "full": ["analyze", "plan", "design", "build", "verify", "integrate", "deploy", "validate"],
}

GATE_PHASES = {
    "fix": ["integrate"],
    "small": ["plan", "integrate"],
    "standard": ["plan", "design", "integrate"],
    "full": ["plan", "design", "integrate", "deploy"],
}

VALID_PHASES = set(PHASE_ORDER)
VALID_STATUSES = {"in_progress", "completed", "skipped"}
