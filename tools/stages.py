from typing import Literal

from fastmcp import FastMCP

from  client import get_client
from  exceptions import NotFoundError, ValidationError
from  models import CreateStageInput
from  tools.projects import _normalize_record


def list_stages(project_id: int, skill_hint: str | None = None) -> list[dict]:
    """List all stages for a given project, ordered by sequence."""
    client = get_client()
    client.ensure_record_exists("project.project", project_id)
    records = client.search_read(
        "project.task.type",
        domain=[("project_ids", "in", [project_id])],
        fields=["id", "name", "sequence", "fold"],
        order="sequence asc",
    )
    return [_normalize_record(r) for r in records]


def move_task_to_stage(task_id: int, stage_id: int, skill_hint: str | None = None) -> dict:
    """Move a task to a different stage. The stage must belong to the task's project."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)

    tasks = client.read("project.task", [task_id], fields=["project_id"])
    if not tasks:
        raise NotFoundError(f"Task {task_id} not found after existence check")
    task = tasks[0]

    project_info = task.get("project_id")
    if isinstance(project_info, (list, tuple)):
        project_id = project_info[0]
    else:
        project_id = project_info

    stage_ids = client.search(
        "project.task.type",
        domain=[("id", "=", stage_id), ("project_ids", "in", [project_id])],
        limit=1,
    )
    if not stage_ids:
        raise ValidationError(
            f"Stage {stage_id} does not belong to project {project_id}"
        )

    client.write("project.task", [task_id], {"stage_id": stage_id})
    return {"task_id": task_id, "stage_id": stage_id, "success": True}


def set_kanban_state(task_id: int, kanban_state: Literal["normal", "done", "blocked"], skill_hint: str | None = None) -> dict:
    """Set the kanban state of a task: normal (in progress), done (ready), or blocked (red).

    Note: This requires the 'kanban_state' field to exist on the project.task model.
    If the field does not exist, an error is raised.
    """
    client = get_client()
    client.ensure_record_exists("project.task", task_id)

    # Check if the kanban_state field exists on this Odoo instance
    field_defs = client.fields_get("project.task", attributes=["name"])
    if "kanban_state" not in field_defs:
        raise ValidationError(
            "The 'kanban_state' field does not exist on project.task in this Odoo instance. "
            "This field may be available in Odoo Enterprise or with specific modules installed."
        )

    client.write("project.task", [task_id], {"kanban_state": kanban_state})
    return {"task_id": task_id, "kanban_state": kanban_state, "success": True}


def create_stage(input: CreateStageInput, skill_hint: str | None = None) -> dict:
    """Create a new Kanban stage (project.task.type) and optionally link it to one or more projects. Returns the new stage id and name."""
    client = get_client()
    values: dict = {
        "name": input.name,
        "sequence": input.sequence,
        "fold": input.folded,
    }
    if input.project_id is not None:
        values["project_ids"] = [[4, input.project_id]]
    try:
        stage_id = client.create("project.task.type", values)
        return {"stage_id": stage_id, "name": input.name, "success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def register(mcp: FastMCP) -> None:
    try:
        from  tools.registry import tool_registry
        tool_registry.register("list_stages", list_stages, project_types=["odoo", "hybrid"])
        tool_registry.register("move_task_to_stage", move_task_to_stage, project_types=["odoo", "hybrid"])
        tool_registry.register("set_kanban_state", set_kanban_state, project_types=["odoo", "hybrid"])
        tool_registry.register("create_stage", create_stage, project_types=["odoo", "hybrid"])
    except ImportError:
        pass
    mcp.tool()(list_stages)
    mcp.tool()(move_task_to_stage)
    mcp.tool()(set_kanban_state)
    mcp.tool()(create_stage)