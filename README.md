# Odoo PM MCP Server

A standalone [Model Context Protocol](https://modelcontextprotocol.io/) server for Odoo 18's Project Management module. Exposes Odoo projects, tasks, and related operations as MCP tools that any MCP-compatible client can consume.

## Prerequisites

- Python 3.11+
- A running Odoo 18 instance with XML-RPC enabled
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

## Installation

```bash
git clone <repo-url> && cd pm-mcp-server
uv sync
```

## Configuration

Copy the example env file and fill in your Odoo credentials:

```bash
cp .env.example .env
```

| Variable | Required | Description |
|---|---|---|
| `ODOO_URL` | Yes | Base URL of the Odoo instance (e.g. `http://172.21.1.15`) |
| `ODOO_DB` | Yes | Odoo database name |
| `ODOO_USERNAME` | Yes | Odoo login username |
| `ODOO_PASSWORD` | Yes* | Odoo login password (not needed if `ODOO_API_KEY` is set) |
| `ODOO_API_KEY` | No* | API key for authentication (takes precedence over password) |
| `ODOO_TIMEOUT` | No | XML-RPC request timeout in seconds (default: `30`) |
| `ODOO_MAX_RETRIES` | No | Max retry attempts for failed calls (default: `3`) |
| `ODOO_DEFAULT_LIMIT` | No | Default record limit for search queries (default: `50`) |

> **Note:** Provide either `ODOO_PASSWORD` or `ODOO_API_KEY`. If using `ODOO_API_KEY`, `ODOO_USERNAME` is still required.

## Running

### stdio transport (default)

```bash
python server.py
# or
uv run fastmcp run server.py:mcp
```

### HTTP transport (SSE)

```bash
python server.py --transport sse --port 8000
# or
uv run fastmcp run server.py:mcp --transport http --port 8000
```

## Connecting an MCP Client

### Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "odoo-pm": {
      "command": "uv",
      "args": ["--directory", "/path/to/pm-mcp-server", "run", "fastmcp", "run", "server.py:mcp"]
    }
  }
}
```

### Remote / HTTP

Point your MCP client at `http://<host>:8000/mcp`.

## Project Structure

```
pm-mcp-server/
├── server.py          # FastMCP server entry point and tool definitions
├── client.py          # OdooClient — XML-RPC wrapper around Odoo's API
├── exceptions.py      # Custom exception hierarchy
├── tools/             # MCP tool modules (imported by server.py)
├── pyproject.toml     # Project metadata and dependencies
└── .env.example       # Template for environment variables
```

## Architecture

```
MCP Client  ──►  FastMCP (server.py)  ──►  OdooClient (client.py)  ──►  Odoo XML-RPC API
```

- **FastMCP** handles MCP protocol concerns (tool registration, transport, serialization).
- **OdooClient** is a thin wrapper around Odoo's XML-RPC `/xmlrpc/2/common` and `/xmlrpc/2/object` endpoints, exposing ORM methods (`search`, `read`, `search_read`, `create`, `write`, `unlink`, `fields_get`, `call`).

## Available Tools

> Tools are still under active development. The server currently registers a placeholder `list_available_tools` and `greet` tool. See `server.py` and `tools/` for the latest set.

## Error Handling

All errors derive from `OdooMCPError`:

| Exception | When |
|---|---|
| `AuthError` | Missing or invalid credentials |
| `NotFoundError` | Requested record does not exist |
| `ValidationError` | Invalid input before the Odoo call |
| `OdooError` | XML-RPC fault or unexpected Odoo error |

## Development

### Running tests

```bash
uv run pytest
```

### Adding a new tool

1. Create a file in `tools/` (e.g. `tools/projects.py`).
2. Import `mcp` from `server` and decorate your function with `@mcp.tool()`.
3. The tool will be auto-registered when `server.py` is loaded.

Example:

```python
from server import mcp
from client import get_client

@mcp.tool()
def list_projects(limit: int = 20) -> list[dict]:
    client = get_client()
    return client.search_read("project.project", limit=limit)
```

## License

MIT