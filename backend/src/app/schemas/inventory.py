from datetime import datetime

from pydantic import BaseModel


class InventoryDependency(BaseModel):
    package_name: str
    installed_version: str


class InventoryEnvironment(BaseModel):
    name: str
    updated_at: datetime | None
    dependencies: list[InventoryDependency]


class InventoryProject(BaseModel):
    name: str
    is_internal: bool = False
    environments: list[InventoryEnvironment]


class ProjectsInventoryResponse(BaseModel):
    total_projects: int
    projects: list[InventoryProject]
