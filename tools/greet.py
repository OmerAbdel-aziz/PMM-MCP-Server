from server import mcp


@mcp.tool
def greet(name: str) -> str:
    return f"Hello, {name}!"