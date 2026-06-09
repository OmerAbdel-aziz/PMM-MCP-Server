import os

from fastmcp import FastMCP

from  client import get_client
from  exceptions import NotFoundError
from  models import LogTimeInput
from  tools.projects import _normalize_record

_DEFAULT_LIMIT = int(os.getenv("ODOO_DEFAULT_LIMIT", "50"))

_TIMESHEET_FIELDS = [
    "id", "task_id", "project_id", "employee_id",
    "date", "unit_amount", "name",
]


def list_timesheets(
    task_id: int | None = None,
    project_id: int | None = None,
    employee_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = _DEFAULT_LIMIT,
    offset: int = 0,
    skill_hint: str | None = None,
) -> list[dict]:
    """List timesheet entries with optional filtering by task, project, employee, or date range."""
    client = get_client()
    domain: list = []
    if task_id is not None:
        domain.append(("task_id", "=", task_id))
    if project_id is not None:
        domain.append(("project_id", "=", project_id))
    if employee_id is not None:
        domain.append(("employee_id", "=", employee_id))
    if date_from is not None:
        domain.append(("date", ">=", date_from))
    if date_to is not None:
        domain.append(("date", "<=", date_to))

    records = client.search_read(
        "account.analytic.line",
        domain=domain,
        fields=_TIMESHEET_FIELDS,
        limit=limit,
        offset=offset,
        order="date desc",
    )
    return [_normalize_record(r) for r in records]


def log_time(input: LogTimeInput, skill_hint: str | None = None) -> dict:
    """Log time against a task. Creates a timesheet entry on account.analytic.line."""
    client = get_client()
    client.ensure_record_exists("project.task", input.task_id)

    tasks = client.read("project.task", [input.task_id], fields=["project_id"])
    if not tasks:
        raise NotFoundError(f"Task {input.task_id} not found")
    task = tasks[0]
    project_info = task.get("project_id")
    if isinstance(project_info, (list, tuple)):
        project_id = project_info[0]
    else:
        project_id = project_info

    values: dict = {
        "task_id": input.task_id,
        "project_id": project_id,
        "date": input.date,
        "unit_amount": input.hours,
        "name": input.description,
    }
    if input.employee_id is not None:
        values["employee_id"] = input.employee_id

    timesheet_id = client.create("account.analytic.line", values)
    return {"timesheet_id": timesheet_id, "task_id": input.task_id, "hours": input.hours, "success": True}


def update_timesheet(
    timesheet_id: int,
    hours: float | None = None,
    description: str | None = None,
    date: str | None = None,
    skill_hint: str | None = None,
) -> dict:
    """Update an existing timesheet entry. Only provided fields are updated."""
    client = get_client()
    client.ensure_record_exists("account.analytic.line", timesheet_id)

    values: dict = {}
    updated_fields: list[str] = []

    if hours is not None:
        values["unit_amount"] = hours
        updated_fields.append("hours")
    if description is not None:
        values["name"] = description
        updated_fields.append("description")
    if date is not None:
        values["date"] = date
        updated_fields.append("date")

    if values:
        client.write("account.analytic.line", [timesheet_id], values)

    return {"timesheet_id": timesheet_id, "updated_fields": updated_fields, "success": True}


def register(mcp: FastMCP) -> None:
    try:
        from  tools.registry import tool_registry
        tool_registry.register("list_timesheets", list_timesheets, project_types=["odoo", "hybrid"])
        tool_registry.register("log_time", log_time, project_types=["odoo", "hybrid"])
        tool_registry.register("update_timesheet", update_timesheet, project_types=["odoo", "hybrid"])
    except ImportError:
        pass
    mcp.tool()(list_timesheets)
    mcp.tool()(log_time)
    mcp.tool()(update_timesheet)