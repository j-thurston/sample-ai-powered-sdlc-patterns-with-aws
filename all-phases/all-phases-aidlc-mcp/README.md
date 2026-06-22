# AI-DLC MCP Server v2

A **standalone-first, zero-config lifecycle manager** for AI-driven development. One MCP connection gives you a complete structured development lifecycle with adaptive phases, enforced approval gates, and AWS Blocks integration.

## What's New in v2

| Feature | v1 | v2 |
|---------|----|----|
| Phases | 6 (fixed) | 8 (adaptive) |
| Approval gates | Cosmetic | State-enforced |
| Scope selection | Manual | Auto-detected |
| Tools | 7 | 20 |
| Architecture | Monolithic (38K) | Modular (252 lines entry) |
| Rollback | None | Full rollback by ID |
| AWS Blocks | None | Discovery, recommend, scaffold |
| Transport | stdio only | stdio + HTTP/SSE |
| Workflows 2.0 | N/A | Graceful deferral |

## Quick Start

```bash
pip install aidlc-mcp
```

Add to your MCP client config:

```json
{
  "mcpServers": {
    "aidlc": {
      "command": "aidlc-mcp",
      "args": []
    }
  }
}
```

Then tell your AI agent:

> "I want to build a task management API"

The server auto-detects your project, selects the right scope, and guides you through the lifecycle.

## Tools (20)

### Lifecycle
| Tool | Description |
|------|-------------|
| `aidlc_init` | Initialize project, detect type/languages/scope |
| `aidlc_next` | Get current status and next action |
| `aidlc_set_phase_status` | Advance phase (with transition validation) |
| `aidlc_update_project_plan` | Update plan files |

### Approval Gates
| Tool | Description |
|------|-------------|
| `aidlc_request_approval` | Request human approval (blocks transitions) |
| `aidlc_resolve_approval` | Approve/reject/approve-with-notes |

### Instructions
| Tool | Description |
|------|-------------|
| `aidlc_phase_instructions` | Context-adaptive phase instructions |

### Artifacts & Decisions
| Tool | Description |
|------|-------------|
| `aidlc_write_artifact` | Write versioned phase artifacts |
| `aidlc_read_artifact` | Read artifact with metadata |
| `aidlc_list_artifacts` | List artifacts (filter by phase/type) |
| `aidlc_record_decision` | Record architectural decisions (ADRs) |

### Verification & Integration
| Tool | Description |
|------|-------------|
| `aidlc_verify` | Structural checks (no LLM) |
| `aidlc_diff_summary` | Summarize staged changes |
| `aidlc_integrate_code` | Move staged code into project (dry-run, rollback) |
| `aidlc_rollback` | Undo an integration |

### AWS Blocks
| Tool | Description |
|------|-------------|
| `blocks_discover` | Browse available Blocks |
| `blocks_recommend` | Get Block recommendations for requirements |
| `blocks_scaffold` | Generate Block initialization code |
| `blocks_spec` | Get full Block API reference |
| `blocks_dev_status` | Check local dev environment |

## Adaptive Scope

No manual configuration. The server detects scope from your intent:

| Scope | Phases | Approval Gates |
|-------|--------|----------------|
| **fix** | analyze → build → verify → integrate | 1 |
| **small** | + plan | 2 |
| **standard** | + design | 3 |
| **full** | + deploy + validate | 4 |

## Customizing Prompts

All phase instructions live in **one file**: `src/aidlc_mcp/prompts/phases.py`

Edit `PHASE_TEMPLATES` to customize how the AI agent is instructed at each phase. This is the key advantage over Workflows 2.0 — one dict, deterministic output.

## HTTP/SSE Transport

```bash
aidlc-mcp --transport http --port 8080
```

Requires: `pip install aidlc-mcp[http]`

## Workflows 2.0 Compatibility

When Workflows 2.0 harness directories are detected (`.kiro/hooks/`, `.claude/`, `.codex/`), the server automatically enters **deferral mode** — it stops driving sequencing and becomes a utility toolbelt for artifacts, blocks, and integration.

## Development

```bash
git clone https://github.com/j-thurston/aidlc-mcp.git
cd aidlc-mcp
pip install -e ".[dev]"
pytest
```

## License

MIT
