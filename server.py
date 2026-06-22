import argparse
import asyncio
from contextlib import asynccontextmanager

from fastmcp import FastMCP


@asynccontextmanager
async def lifespan(app):
    """Initialize the Odoo RPC client before accepting any MCP requests."""
    from client import get_client
    client = get_client()
    try:
        await asyncio.wait_for(
            asyncio.to_thread(client.authenticate),
            timeout=client.timeout + 5,
        )
    except asyncio.TimeoutError as exc:
        raise RuntimeError(
            f"Odoo authentication timed out after {client.timeout + 5}s. "
            "Check ODOO_URL and that the Odoo server is reachable."
        ) from exc
    yield


mcp = FastMCP(
    name="Odoo PM MCP server",
    version="0.1.0",
    lifespan=lifespan,
)


from tools.projects import register as _reg_projects
from tools.tasks import register as _reg_tasks
from tools.stages import register as _reg_stages
from tools.timesheets import register as _reg_timesheets
from tools.attachments import register as _reg_attachments
from tools.custom_fields import register as _reg_custom_fields
from tools.validation import register as _reg_validation

_reg_projects(mcp)
_reg_tasks(mcp)
_reg_stages(mcp)
_reg_timesheets(mcp)
_reg_attachments(mcp)
_reg_custom_fields(mcp)
_reg_validation(mcp)


@mcp.tool()
def list_available_tools(project_id: int, skill_hint: str | None = None) -> list[str]:
    from tools.registry import tool_registry
    project_type = "odoo"
    if project_id:
        try:
            from client import get_client
            client = get_client()
            projects = client.read("project.project", [project_id], fields=["id"])
            if projects:
                project_type = "odoo"
        except Exception:
            pass
    return tool_registry.list_tool_names(project_type)


def main():
    parser = argparse.ArgumentParser(description="Odoo 18 Project Management MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse", "http", "streamable-http"],
        default="stdio",
        help="Transport mode: stdio (default), sse, http/streamable-http",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port for HTTP/SSE transport (default: 8000)")

    args = parser.parse_args()

    transport = args.transport
    run_kwargs = {"transport": transport}

    if transport != "stdio":
        run_kwargs["host"] = args.host
        run_kwargs["port"] = args.port

    mcp.run(**run_kwargs)

if __name__ == "__main__":
    main()