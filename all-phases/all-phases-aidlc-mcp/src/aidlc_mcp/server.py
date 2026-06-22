"""AI-DLC MCP Server v2 — Entry point."""

import sys
import asyncio
import argparse
from typing import Dict, Any, List

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
except ImportError:
    print("Error: MCP SDK not installed. Run: pip install mcp", file=sys.stderr)
    sys.exit(1)

from .tools.lifecycle import aidlc_init, aidlc_next, aidlc_set_phase_status, aidlc_update_project_plan
from .tools.gates import aidlc_request_approval, aidlc_resolve_approval
from .tools.instructions import aidlc_phase_instructions
from .tools.artifacts import aidlc_write_artifact, aidlc_read_artifact, aidlc_list_artifacts, aidlc_record_decision
from .tools.verify import aidlc_verify, aidlc_diff_summary
from .tools.integration import aidlc_integrate_code, aidlc_rollback
from .blocks.tools import blocks_discover, blocks_recommend, blocks_scaffold, blocks_spec, blocks_dev_status

app = Server("aidlc-mcp")

# Tool registry: name → (handler, Tool definition)
TOOLS: Dict[str, tuple] = {}


def _reg(name: str, desc: str, schema: dict, handler):
    TOOLS[name] = (handler, Tool(name=name, description=desc, inputSchema=schema))


# --- Lifecycle (4) ---
_reg("aidlc_init", "Initialize AI-DLC project. Detects project type, languages, frameworks, and auto-selects scope.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string", "description": "Absolute path to project root"},
        "intent": {"type": "string", "description": "What you're building or changing"},
    }, "required": ["projectPath", "intent"]
}, aidlc_init)

_reg("aidlc_next", "Get current project status and what to do next.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string", "description": "Path to project root"},
    }, "required": ["projectPath"]
}, aidlc_next)

_reg("aidlc_set_phase_status", "Update phase status. Validates transitions and enforces gates.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "phase": {"type": "string", "enum": ["analyze", "plan", "design", "build", "verify", "integrate", "deploy", "validate"]},
        "status": {"type": "string", "enum": ["in_progress", "completed", "skipped"]},
    }, "required": ["projectPath", "phase", "status"]
}, aidlc_set_phase_status)

_reg("aidlc_update_project_plan", "Update a plan file with new information.", {
    "type": "object", "properties": {
        "planFile": {"type": "string", "description": "Path to plan markdown file"},
        "updates": {"type": "string", "description": "Content to append"},
        "title": {"type": "string", "description": "Update section title"},
    }, "required": ["planFile", "updates", "title"]
}, aidlc_update_project_plan)

# --- Gates (2) ---
_reg("aidlc_request_approval", "Request human approval. Writes blocking gate to state.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "phase": {"type": "string"},
        "title": {"type": "string"},
        "deliverables": {"type": "array", "items": {"type": "string"}},
        "proposedActions": {"type": "array", "items": {"type": "string"}},
    }, "required": ["projectPath", "phase", "title", "deliverables", "proposedActions"]
}, aidlc_request_approval)

_reg("aidlc_resolve_approval", "Resolve a pending approval gate.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "resolution": {"type": "string", "enum": ["approved", "rejected", "approved_with_notes"]},
        "feedback": {"type": "string", "description": "Feedback or notes"},
    }, "required": ["projectPath", "resolution"]
}, aidlc_resolve_approval)

# --- Instructions (1) ---
_reg("aidlc_phase_instructions", "Get context-adaptive instructions for a phase.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "phase": {"type": "string", "enum": ["analyze", "plan", "design", "build", "verify", "integrate", "deploy", "validate"]},
    }, "required": ["projectPath", "phase"]
}, aidlc_phase_instructions)

# --- Artifacts (4) ---
_reg("aidlc_write_artifact", "Write a phase artifact with metadata.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "name": {"type": "string", "description": "Filename (e.g. 'architecture.md')"},
        "content": {"type": "string"},
        "phase": {"type": "string"},
        "type": {"type": "string", "enum": ["plan", "design", "spec", "test-strategy", "decision", "runbook", "notes"]},
    }, "required": ["projectPath", "name", "content", "phase"]
}, aidlc_write_artifact)

_reg("aidlc_read_artifact", "Read an artifact.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "name": {"type": "string"},
    }, "required": ["projectPath", "name"]
}, aidlc_read_artifact)

_reg("aidlc_list_artifacts", "List artifacts, optionally filtered.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "phase": {"type": "string"},
        "type": {"type": "string"},
    }, "required": ["projectPath"]
}, aidlc_list_artifacts)

_reg("aidlc_record_decision", "Record an architectural decision (ADR).", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "title": {"type": "string"},
        "decision": {"type": "string"},
        "rationale": {"type": "string"},
        "alternatives": {"type": "array", "items": {"type": "string"}},
        "phase": {"type": "string"},
    }, "required": ["projectPath", "title", "decision", "rationale"]
}, aidlc_record_decision)

# --- Verification (2) ---
_reg("aidlc_verify", "Run structural verification checks.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "checks": {"type": "array", "items": {"type": "string", "enum": ["structure", "tests-exist", "artifacts-complete", "all"]}, "default": ["all"]},
    }, "required": ["projectPath"]
}, aidlc_verify)

_reg("aidlc_diff_summary", "Summarize changes in staging.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "since": {"type": "string", "description": "Phase name or ISO timestamp"},
    }, "required": ["projectPath"]
}, aidlc_diff_summary)

# --- Integration (2) ---
_reg("aidlc_integrate_code", "Move staged code into project. Supports dry-run and rollback.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "dryRun": {"type": "boolean", "default": False},
        "targets": {"type": "array", "items": {"type": "string"}, "description": "Specific files to integrate"},
    }, "required": ["projectPath"]
}, aidlc_integrate_code)

_reg("aidlc_rollback", "Rollback a previous integration.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "rollbackId": {"type": "string", "description": "Rollback ID or 'latest'"},
    }, "required": ["projectPath", "rollbackId"]
}, aidlc_rollback)

# --- AWS Blocks (5) ---
_reg("blocks_discover", "List available AWS Blocks. Filter by category or search.", {
    "type": "object", "properties": {
        "category": {"type": "string", "enum": ["data", "auth", "compute", "ai", "communication", "observability", "hosting"]},
        "search": {"type": "string", "description": "Search by capability"},
    }
}, blocks_discover)

_reg("blocks_recommend", "Recommend Blocks based on requirements.", {
    "type": "object", "properties": {
        "requirements": {"type": "string"},
        "existingBlocks": {"type": "array", "items": {"type": "string"}},
    }, "required": ["requirements"]
}, blocks_recommend)

_reg("blocks_scaffold", "Generate Block initialization code.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
        "blocks": {"type": "array", "items": {"type": "string"}},
        "scopeName": {"type": "string", "default": "app"},
    }, "required": ["projectPath", "blocks"]
}, blocks_scaffold)

_reg("blocks_spec", "Get full Block specification.", {
    "type": "object", "properties": {
        "block": {"type": "string"},
        "sections": {"type": "array", "items": {"type": "string", "enum": ["api", "config", "types", "errors", "examples"]}},
    }, "required": ["block"]
}, blocks_spec)

_reg("blocks_dev_status", "Check local Blocks development status.", {
    "type": "object", "properties": {
        "projectPath": {"type": "string"},
    }, "required": ["projectPath"]
}, blocks_dev_status)


# --- MCP Handlers ---
@app.list_tools()
async def list_tools() -> List[Tool]:
    return [t[1] for t in TOOLS.values()]


@app.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    try:
        if name not in TOOLS:
            raise ValueError(f"Unknown tool: {name}")
        handler = TOOLS[name][0]
        return await handler(arguments)
    except ValueError as e:
        return [TextContent(type="text", text=f"❌ Validation error: {e}")]
    except Exception as e:
        print(f"Error in {name}: {type(e).__name__}: {e}", file=sys.stderr)
        return [TextContent(type="text", text=f"❌ Operation failed: {type(e).__name__}. Check server logs.")]


# --- Entry points ---
async def _run_stdio():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


def main():
    parser = argparse.ArgumentParser(description="AI-DLC MCP Server v2")
    parser.add_argument("--transport", choices=["stdio", "http"], default="stdio")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    if args.transport == "stdio":
        asyncio.run(_run_stdio())
    else:
        # HTTP/SSE transport — requires mcp[server] with SSE support
        try:
            from mcp.server.sse import SseServerTransport
            from starlette.applications import Starlette
            from starlette.routing import Route
            import uvicorn

            sse = SseServerTransport("/messages")

            async def handle_sse(request):
                async with sse.connect_sse(request.scope, request.receive, request._send) as streams:
                    await app.run(streams[0], streams[1], app.create_initialization_options())

            starlette_app = Starlette(routes=[Route("/sse", endpoint=handle_sse), Route("/messages", endpoint=sse.handle_post_message, methods=["POST"])])
            uvicorn.run(starlette_app, host="0.0.0.0", port=args.port)
        except ImportError:
            print("HTTP transport requires: pip install mcp[server] starlette uvicorn", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
