from fastmcp import FastMCP

from  client import get_client
from  exceptions import NotFoundError
from  tools.projects import _normalize_record


def list_task_custom_fields(include_standard_fields: bool = False, skill_hint: str | None = None) -> list[dict]:
    """List custom (x_ prefixed) fields on project.task, or all fields if include_standard_fields is True."""
    client = get_client()
    all_fields = client.fields_get("project.task", attributes=["name", "string", "type", "store", "required", "readonly", "help"])
    result = []
    for field_name, meta in all_fields.items():
        if not include_standard_fields and not field_name.startswith("x_"):
            continue
        result.append({
            "name": field_name,
            "string": meta.get("string", ""),
            "type": meta.get("type", ""),
            "store": meta.get("store", True),
            "required": meta.get("required", False),
            "readonly": meta.get("readonly", False),
            "help": meta.get("help", ""),
        })
    return result


def read_task_fields(task_id: int, field_names: list[str], skill_hint: str | None = None) -> dict:
    """Read specific field values from a task by field names."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)
    records = client.read("project.task", [task_id], fields=field_names)
    if not records:
        raise NotFoundError(f"Task {task_id} not found")
    normalized = _normalize_record(records[0])
    return {k: v for k, v in normalized.items() if k in field_names or k == "id"}


def write_task_fields(task_id: int, field_values: dict, skill_hint: str | None = None) -> dict:
    """Write custom field values to a task. Returns the written field names."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)
    client.write("project.task", [task_id], field_values)
    return {"task_id": task_id, "written_fields": list(field_values.keys()), "success": True}


def register(mcp: FastMCP) -> None:
    try:
        from  tools.registry import tool_registry
        tool_registry.register("list_task_custom_fields", list_task_custom_fields, project_types=["odoo", "hybrid"])
        tool_registry.register("read_task_fields", read_task_fields, project_types=["odoo", "hybrid"])
        tool_registry.register("write_task_fields", write_task_fields, project_types=["odoo", "hybrid"])
    except ImportError:
        pass
    mcp.tool()(list_task_custom_fields)
    mcp.tool()(read_task_fields)
    mcp.tool()(write_task_fields)