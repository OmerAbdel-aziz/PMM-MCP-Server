import argparse

from fastmcp import FastMCP


mcp = FastMCP(
    name="Odoo PM MCP server",
    version="0.1.0",
)



#Register All Needed Odoo Tools



@mcp.tool()
def list_available_tools(project_id: int, skill_hint: str | None = None) -> list[str]:
    pass



def main():
    parser = argparse.ArgumentParser(description="Odoo 18 Project Management MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse"],
        default="stdio",
        help="Transport mode: stdio (default) or sse",
    )
    parser.add_argument("--port", type=int, default=8000, help="Port for SSE transport (default: 8000)")


    args = parser.parse_args()

    if args.transport == "sse":
        mcp.run(transport="sse", port=args.port)
    else:
        mcp.run()

if __name__ == "__main__":
    main()