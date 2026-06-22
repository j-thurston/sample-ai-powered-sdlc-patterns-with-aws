# Customizing Phase Prompts

All phase instructions live in a single file:

```
src/aidlc_mcp/prompts/phases.py
```

## Structure

```python
PHASE_TEMPLATES = {
    "analyze": {
        "objective": "...",
        "instructions": "...",       # Main prompt text — supports {variables}
        "required_outputs": [...],
        "quality_criteria": [...],
        "tools": [...],              # Tools the agent should use
    },
    "plan": { ... },
    "design": { ... },
    "build": { ... },
    "verify": { ... },
    "integrate": { ... },
    "deploy": { ... },
    "validate": { ... },
}
```

## Available Template Variables

These are automatically injected based on project detection:

| Variable | Example | Source |
|----------|---------|--------|
| `{project_type}` | `"brownfield"` | `aidlc_init` detection |
| `{languages}` | `"python, typescript"` | Config file detection |
| `{frameworks}` | `"fastapi, react"` | Dependency detection |
| `{scope}` | `"standard"` | Scope detection |
| `{blocks_available}` | `True` | package.json check |
| `{feature_id}` | `"user-auth-flow"` | From init intent |

## How to Customize

1. Edit `PHASE_TEMPLATES` in `prompts/phases.py`
2. Restart the MCP server (reconnect your client)
3. New instructions take effect immediately

## Key Design Principle

Unlike Workflows 2.0 which scatters prompts across 32+ files with 11 agent personas, AI-DLC keeps everything in **one dict, one file**. Change one place, affect all projects.

## Adding a New Phase

To add a custom phase (not recommended unless extending the lifecycle):

1. Add the phase name to `phases/sequences.py` → `PHASE_ORDER`
2. Add it to the appropriate `SCOPE_PHASES` entries
3. Add a template to `PHASE_TEMPLATES`
4. The server picks it up automatically
