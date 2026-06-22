# MCP Client Configuration

## Installation

```bash
pip install aidlc-mcp
```

## Kiro CLI

Add to `~/.kiro/settings.json` (or project `.kiro/settings.json`):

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

## Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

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

## Cursor

Add to `.cursor/mcp.json`:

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

## VS Code (Copilot)

Add to `.vscode/mcp.json`:

```json
{
  "servers": {
    "aidlc": {
      "command": "aidlc-mcp",
      "args": []
    }
  }
}
```

## HTTP/SSE Transport

For web-based or remote clients:

```bash
pip install aidlc-mcp[http]
aidlc-mcp --transport http --port 8080
```

Connect to `http://localhost:8080/sse` for SSE stream, POST to `http://localhost:8080/messages`.
