from pydantic import BaseModel, Field


class CreateTaskInput(BaseModel):
    project_id: int
    name: str
    description: str | None = None
    stage_id: int | None = None
    assignee_ids: list[int] = Field(default_factory=list)
    deadline: str | None = None
    priority: str = "0"
    tag_ids: list[int] = Field(default_factory=list)
    parent_id: int | None = None
    custom_fields: dict = Field(default_factory=dict)


class UpdateTaskInput(BaseModel):
    task_id: int
    name: str | None = None
    description: str | None = None
    stage_id: int | None = None
    assignee_ids: list[int] | None = None
    deadline: str | None = None
    priority: str | None = None
    tag_ids: list[int] | None = None
    custom_fields: dict = Field(default_factory=dict)


class LogTimeInput(BaseModel):
    task_id: int
    date: str
    hours: float
    description: str
    employee_id: int | None = None