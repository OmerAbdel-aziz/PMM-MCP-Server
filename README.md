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

### stdio transport (default, for local clients like Claude Desktop)

```bash
python server.py
# or
uv run fastmcp run server.py:mcp
```

### Streamable HTTP transport (recommended for remote/API access)

```bash
python server.py --transport http --host 127.0.0.1 --port 8000
```

### SSE transport (legacy, for compatibility)

```bash
python server.py --transport sse --host 127.0.0.1 --port 8000
```

### CLI options

| Flag | Default | Description |
|---|---|---|
| `--transport` | `stdio` | `stdio`, `http` (streamable-http), or `sse` |
| `--host` | `127.0.0.1` | Bind address (use `0.0.0.0` for all interfaces) |
| `--port` | `8000` | Port for HTTP/SSE transports |

## Connecting AI Platforms

### Claude — API (MCP Connector)

Use Anthropic's Messages API with the MCP connector beta. The server must be publicly accessible over HTTPS.

```python
import anthropic

client = anthropic.Anthropic()

response = client.beta.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=1024,
    messages=[{"role": "user", "content": "List all projects"}],
    mcp_servers=[{
        "type": "url",
        "url": "https://mcp.yourdomain.com/mcp",
        "name": "odoo-pm",
    }],
    tools=[{"type": "mcp_toolset", "mcp_server_name": "odoo-pm"}],
    betas=["mcp-client-2025-11-20"],
)
```

### Claude Desktop (stdio, local)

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

Config file location by OS:

| OS | Path |
|---|---|
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |

### OpenAI / ChatGPT — API (Responses API)

```bash
curl https://api.openai.com/v1/responses \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4.1",
    "input": "List all projects",
    "tools": [{
      "type": "mcp",
      "server_label": "odoo-pm",
      "server_url": "https://mcp.yourdomain.com/sse",
      "require_approval": "never"
    }]
  }'
```

For ChatGPT web, go to **Settings > Apps & Connectors** and add `https://mcp.yourdomain.com/sse`.

### Gemini — Bridge

Gemini doesn't natively support MCP. Use the included bridge:

```bash
# Install Gemini bridge dependencies
uv sync --extra gemini

# Set your Gemini API key
export GEMINI_API_KEY=your-key

# Run a query
python gemini_bridge.py --mcp-url https://mcp.yourdomain.com/mcp --prompt "List all projects"
```

Or use it as a module:

```python
from gemini_bridge import GeminiMCPBridge

bridge = GeminiMCPBridge(mcp_url="https://mcp.yourdomain.com/mcp")
result = bridge.chat("List all projects")
```

### Remote MCP endpoints

| Transport | URL | Use with |
|---|---|---|
| Streamable HTTP | `https://mcp.yourdomain.com/mcp` | Claude API, Gemini bridge |
| SSE | `https://mcp.yourdomain.com/sse` | OpenAI / ChatGPT |

## Production Deployment

### systemd service

```bash
sudo cp deploy/odoo-mcp.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now odoo-mcp
```

### Reverse proxy (HTTPS)

**Caddy** (recommended — auto-HTTPS via Let's Encrypt):

```bash
# Install: https://caddyserver.com/docs/install
sudo cp deploy/Caddyfile /etc/caddy/Caddyfile
# Edit the domain name in the Caddyfile
sudo systemctl restart caddy
```

**Nginx** (alternative):

```bash
sudo cp deploy/nginx.conf /etc/nginx/sites-available/odoo-mcp
sudo ln -s /etc/nginx/sites-available/odoo-mcp /etc/nginx/sites-enabled/
# Edit the domain name in the config
sudo certbot --nginx -d mcp.yourdomain.com
sudo systemctl reload nginx
```

> **Important:** Set `proxy_read_timeout 86400s` (Nginx) or equivalent for SSE/Streamable HTTP long-lived connections.

## Project Structure

```
pm-mcp-server/
├── server.py              # FastMCP server entry point and tool definitions
├── client.py              # OdooClient — XML-RPC wrapper around Odoo's API
├── gemini_bridge.py       # Gemini MCP bridge (Google Gemini API adapter)
├── exceptions.py          # Custom exception hierarchy
├── models.py              # Pydantic input models
├── tools/                 # MCP tool modules (imported by server.py)
├── config/                # Project context configuration
├── deploy/                # Deployment configs
│   ├── Caddyfile          # Caddy reverse proxy (auto-HTTPS)
│   ├── nginx.conf         # Nginx reverse proxy config
│   └── odoo-mcp.service   # systemd service unit file
├── pyproject.toml         # Project metadata and dependencies
└── .env.example           # Template for environment variables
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