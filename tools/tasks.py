import os

from fastmcp import FastMCP

from  client import get_client
from  config.project_context import load_project_context
from  exceptions import NotFoundError, ValidationError
from  models import CreateTaskInput, UpdateTaskInput
from  tools.projects import _normalize_record

_DEFAULT_LIMIT = int(os.getenv("ODOO_DEFAULT_LIMIT", "50"))

_TASK_FIELDS = [
    "id", "name", "description", "project_id", "stage_id",
    "user_ids", "date_deadline", "priority",
    "tag_ids", "parent_id", "active",
]


def list_tasks(
    project_id: int | None = None,
    stage_id: int | None = None,
    assignee_id: int | None = None,
    kanban_state: str | None = None,
    deadline_from: str | None = None,
    deadline_to: str | None = None,
    search_term: str | None = None,
    limit: int = _DEFAULT_LIMIT,
    offset: int = 0,
    skill_hint: str | None = None,
) -> list[dict]:
    """List tasks with optional filtering by project, stage, assignee, kanban state, deadline, or search term."""
    client = get_client()
    domain: list = [("active", "=", True)]

    if project_id is not None:
        domain.append(("project_id", "=", project_id))
    if stage_id is not None:
        domain.append(("stage_id", "=", stage_id))
    if assignee_id is not None:
        domain.append(("user_ids", "in", [assignee_id]))
    if kanban_state is not None:
        valid_states = {"normal", "done", "blocked"}
        if kanban_state not in valid_states:
            raise ValidationError(f"kanban_state must be one of {valid_states}, got '{kanban_state}'")
        domain.append(("kanban_state", "=", kanban_state))
    if deadline_from is not None:
        domain.append(("date_deadline", ">=", deadline_from))
    if deadline_to is not None:
        domain.append(("date_deadline", "<=", deadline_to))
    if search_term is not None:
        domain.append("|")
        domain.append(("name", "ilike", search_term))
        domain.append(("description", "ilike", search_term))

    records = client.search_read(
        "project.task",
        domain=domain,
        fields=_TASK_FIELDS,
        limit=limit,
        offset=offset,
        order="date_deadline asc, name asc",
    )
    return [_normalize_record(r) for r in records]


def get_task(
    task_id: int,
    include_custom_fields: bool = True,
    skill_hint: str | None = None,
) -> dict:
    """Get full details of a task by its ID, optionally including custom fields."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)

    fields = list(_TASK_FIELDS)
    if include_custom_fields:
        all_fields = client.fields_get("project.task", attributes=["name", "store", "type"])
        custom_field_names = [
            name for name, meta in all_fields.items()
            if name.startswith("x_") and meta.get("store", True)
        ]
        fields = list(set(fields) | set(custom_field_names))

    tasks = client.read("project.task", [task_id], fields=fields)
    if not tasks:
        raise NotFoundError(f"Task {task_id} not found")
    result = _normalize_record(tasks[0])

    project_id = result.get("project_id")
    if isinstance(project_id, dict):
        project_id = project_id.get("id")
    if project_id:
        result["project_context"] = load_project_context(int(project_id), skill_hint=skill_hint).model_dump()

    return result


def create_task(input: CreateTaskInput, skill_hint: str | None = None) -> dict:
    """Create a new task in Odoo project management."""
    client = get_client()
    values: dict = {
        "project_id": input.project_id,
        "name": input.name,
    }
    if input.description is not None:
        values["description"] = input.description
    if input.stage_id is not None:
        values["stage_id"] = input.stage_id
    if input.assignee_ids:
        values["user_ids"] = [(6, 0, input.assignee_ids)]
    if input.deadline is not None:
        values["date_deadline"] = input.deadline
    if input.priority != "0":
        values["priority"] = input.priority
    if input.tag_ids:
        values["tag_ids"] = [(6, 0, input.tag_ids)]
    if input.parent_id is not None:
        values["parent_id"] = input.parent_id
    values.update(input.custom_fields)

    task_id = client.create("project.task", values)
    return {"task_id": task_id, "success": True}


def update_task(input: UpdateTaskInput, skill_hint: str | None = None) -> dict:
    """Update an existing task's fields. Only provided fields are updated."""
    client = get_client()
    client.ensure_record_exists("project.task", input.task_id)

    values: dict = {}
    updated_fields: list[str] = []

    if input.name is not None:
        values["name"] = input.name
        updated_fields.append("name")
    if input.description is not None:
        values["description"] = input.description
        updated_fields.append("description")
    if input.stage_id is not None:
        values["stage_id"] = input.stage_id
        updated_fields.append("stage_id")
    if input.assignee_ids is not None:
        values["user_ids"] = [(6, 0, input.assignee_ids)]
        updated_fields.append("user_ids")
    if input.deadline is not None:
        values["date_deadline"] = input.deadline
        updated_fields.append("date_deadline")
    if input.priority is not None:
        values["priority"] = input.priority
        updated_fields.append("priority")
    if input.tag_ids is not None:
        values["tag_ids"] = [(6, 0, input.tag_ids)]
        updated_fields.append("tag_ids")
    values.update(input.custom_fields)
    if input.custom_fields:
        updated_fields.extend(input.custom_fields.keys())

    if values:
        client.write("project.task", [input.task_id], values)

    return {"task_id": input.task_id, "updated_fields": updated_fields, "success": True}


def archive_task(task_id: int, restore: bool = False, skill_hint: str | None = None) -> dict:
    """Archive a task (or restore it if restore=True) by toggling the active field."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)
    active = restore
    client.write("project.task", [task_id], {"active": active})
    return {"task_id": task_id, "archived": not restore, "success": True}


def delete_task(task_id: int, skill_hint: str | None = None) -> dict:
    """Delete a task from Odoo project management."""
    client = get_client()
    client.ensure_record_exists("project.task", task_id)
    client.unlink("project.task", [task_id])
    return {"task_id": task_id, "success": True}


def register(mcp: FastMCP) -> None:
    try:
        from  tools.registry import tool_registry
        tool_registry.register("list_tasks", list_tasks, project_types=["odoo", "hybrid"])
        tool_registry.register("get_task", get_task, project_types=["odoo", "hybrid"])
        tool_registry.register("create_task", create_task, project_types=["odoo", "hybrid"])
        tool_registry.register("update_task", update_task, project_types=["odoo", "hybrid"])
        tool_registry.register("archive_task", archive_task, project_types=["odoo", "hybrid"])
        tool_registry.register("delete_task", delete_task, project_types=["odoo", "hybrid"])
    except ImportError:
        pass
    mcp.tool()(list_tasks)
    mcp.tool()(get_task)
    mcp.tool()(create_task)
    mcp.tool()(update_task)
    mcp.tool()(archive_task)
    mcp.tool()(delete_task)