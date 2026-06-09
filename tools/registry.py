import functools
import time
from typing import Callable, Literal

from fastmcp import FastMCP


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, dict[str, Callable]] = {
            "odoo": {},
            "web": {},
            "mobile": {},
            "hybrid": {},
            "common": {},
        }

    def register(
        self,
        tool_name: str,
        tool_fn: Callable,
        project_types: list[Literal["odoo", "web", "mobile", "hybrid", "common"]],
    ):
        wrapped = _logged_tool(tool_fn)
        for ptype in project_types:
            self._tools[ptype][tool_name] = wrapped

    def get_tools(self, project_type: str) -> dict[str, Callable]:
        common = self._tools.get("common", {})
        specific = self._tools.get(project_type, {})
        return {**common, **specific}

    def list_tool_names(self, project_type: str) -> list[str]:
        return sorted(self.get_tools(project_type).keys())

    def register_to_mcp(self, mcp: FastMCP, project_type: str):
        tools = self.get_tools(project_type)
        for name, fn in tools.items():
            mcp.tool(name=name)(fn)


def _logged_tool(fn):
    try:
        from  observability import mcp_logger

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = fn(*args, **kwargs)
                success = True
                error = None
                return result
            except Exception as e:
                success = False
                error = str(e)
                raise
            finally:
                latency = (time.time() - start) * 1000
                project_id = kwargs.get("project_id")
                if project_id is None:
                    for arg_name in ("task_id", "timesheet_id"):
                        if arg_name in kwargs:
                            project_id = kwargs[arg_name]
                            break
                mcp_logger.log_tool_call(
                    tool_name=fn.__name__,
                    project_id=project_id,
                    project_type=None,
                    latency_ms=latency,
                    success=success,
                    error=error,
                )

        return wrapper
    except ImportError:
        return fn


tool_registry = ToolRegistry()

