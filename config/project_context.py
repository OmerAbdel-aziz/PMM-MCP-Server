from pydantic import BaseModel


class ProjectContext(BaseModel):
    project_id: int
    target_stack: str = "odoo"
    tech_stack: list[str] = []


def load_project_context(project_id: int, skill_hint: str | None = None) -> ProjectContext:
    return ProjectContext(project_id=project_id)