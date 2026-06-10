import os

from fastmcp import FastMCP

from  client import get_client
from  models import CreateProjectInput

_DEFAULT_LIMIT = int(os.getenv("ODOO_DEFAULT_LIMIT", "50"))

_PROJECT_FIELDS = [
    "id", "name", "description", "user_id", "partner_id",
    "date_start", "date", "task_count", "alias_email",
    "privacy_visibility", "active",
]


def _normalize_many2one(field_value):
    if isinstance(field_value, (list, tuple)) and len(field_value) == 2:
        return {"id": field_value[0], "name": field_value[1]}
    return field_value


def _normalize_record(record: dict) -> dict:
    result = {}
    for key, value in record.items():
        if isinstance(value, (list, tuple)) and len(value) == 2 and isinstance(value[0], int) and isinstance(value[1], str):
            result[key] = _normalize_many2one(value)
        elif isinstance(value, (list, tuple)):
            result[key] = value
        else:
            result[key] = value
    return result


def list_projects(active: bool = True, limit: int = _DEFAULT_LIMIT, offset: int = 0, skill_hint: str | None = None) -> list[dict]:
    """List all projects in Odoo, optionally filtering by active status."""
    client = get_client()
    domain = [("active", "=", active)]
    records = client.search_read(
        "project.project",
        domain=domain,
        fields=_PROJECT_FIELDS,
        limit=limit,
        offset=offset,
        order="name asc",
    )
    return [_normalize_record(r) for r in records]


def get_project(project_id: int, skill_hint: str | None = None) -> dict:
    """Get full details of a project by its ID, including its stages."""
    client = get_client()
    client.ensure_record_exists("project.project", project_id)
    projects = client.read("project.project", [project_id], fields=_PROJECT_FIELDS)
    if not projects:
        from  exceptions import NotFoundError
        raise NotFoundError(f"project.project record with id {project_id} not found")
    project = _normalize_record(projects[0])
    stages = client.search_read(
        "project.task.type",
        domain=[("project_ids", "in", [project_id])],
        fields=["id", "name", "sequence", "fold", "description"],
        order="sequence asc",
    )
    return {"project": project, "stages": [_normalize_record(s) for s in stages]}


def create_project(input: CreateProjectInput, skill_hint: str | None = None) -> dict:
    """Create a new project in Odoo. Returns the new project's id and name."""
    client = get_client()
    values: dict = {"name": input.name}
    if input.description is not None:
        values["description"] = input.description
    if input.privacy_visibility is not None:
        values["privacy_visibility"] = input.privacy_visibility
    if input.user_id is not None:
        values["user_id"] = input.user_id
    if input.active is not None:
        values["active"] = input.active
    try:
        project_id = client.create("project.project", values)
        return {"project_id": project_id, "name": input.name, "success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def register(mcp: FastMCP) -> None:
    try:
        from  tools.registry import tool_registry
        tool_registry.register("list_projects", list_projects, project_types=["odoo", "hybrid"])
        tool_registry.register("get_project", get_project, project_types=["odoo", "hybrid"])
        tool_registry.register("create_project", create_project, project_types=["odoo", "hybrid"])
    except ImportError:
        pass
    mcp.tool()(list_projects)
    mcp.tool()(get_project)
    mcp.tool()(create_project)