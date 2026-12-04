from datetime import date
from decimal import Decimal
from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    StringConstraints,
    field_validator,
)

from app.schemas.transaction import rupees_to_paise


def validate_year_month(value: str) -> str:
    year, month = (int(part) for part in value.split("-"))
    date(year, month, 1)
    return value


YearMonth = Annotated[
    str,
    StringConstraints(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$"),
    AfterValidator(validate_year_month),
]


class BudgetUpdate(BaseModel):
    limit_rupees: Decimal

    @field_validator("limit_rupees", mode="before")
    @classmethod
    def validate_limit(cls, value: Any) -> Decimal:
        paise = rupees_to_paise(value, allow_zero=True)
        return Decimal(paise) / 100


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    year_month: YearMonth
    limit_paise: int
    limit_rupees: str
    is_inherited: bool

    @classmethod
    def create(cls, year_month: str, limit_paise: int, is_inherited: bool):
        return cls(
            year_month=year_month,
            limit_paise=limit_paise,
            limit_rupees=f"{Decimal(limit_paise) / 100:.2f}",
            is_inherited=is_inherited,
        )
