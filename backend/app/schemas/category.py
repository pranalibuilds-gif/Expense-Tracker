import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.models.category import CategoryType

CategoryName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]
CategoryIcon = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
]


class CategoryCreate(BaseModel):
    name: CategoryName
    type: CategoryType
    color: str = Field(default="#64748B", pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: CategoryIcon = "tag"


class CategoryUpdate(BaseModel):
    name: CategoryName | None = None
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: CategoryIcon | None = None

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Category fields cannot be null")
        return self


class CategoryArchiveUpdate(BaseModel):
    is_archived: bool


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    type: CategoryType
    color: str
    icon: str
    is_archived: bool
    is_system: bool

    @classmethod
    def from_category(cls, category) -> "CategoryResponse":
        return cls(
            id=category.id,
            name=category.name,
            type=category.type,
            color=category.color,
            icon=category.icon,
            is_archived=category.is_archived,
            is_system=category.user_id is None,
        )
