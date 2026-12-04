import uuid
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.models.category import CategoryType
from app.models.transaction import TransactionType

MAX_AMOUNT_PAISE = 2**63 - 1
TransactionTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
]


def rupees_to_paise(value: Any, *, allow_zero: bool = False) -> int:
    if isinstance(value, bool):
        raise ValueError("Amount must be a positive rupee value with at most two decimals")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Amount must be a valid decimal rupee value")
    if not amount.is_finite() or amount < 0 or (amount == 0 and not allow_zero):
        raise ValueError("Amount must be greater than zero")
    if amount > Decimal(MAX_AMOUNT_PAISE) / 100:
        raise ValueError("Amount exceeds the supported maximum")
    try:
        rounded = amount.quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ValueError("Amount must have at most two decimal places")
    if amount != rounded:
        raise ValueError("Amount must have at most two decimal places")
    paise = int(rounded * 100)
    return paise


class TransactionCreate(BaseModel):
    type: TransactionType
    amount_rupees: Decimal
    category_id: uuid.UUID
    transaction_date: date
    title: TransactionTitle
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("amount_rupees", mode="before")
    @classmethod
    def validate_amount(cls, value: Any) -> Decimal:
        cents = rupees_to_paise(value)
        return Decimal(cents) / 100


class TransactionUpdate(BaseModel):
    type: TransactionType | None = None
    amount_rupees: Decimal | None = None
    category_id: uuid.UUID | None = None
    transaction_date: date | None = None
    title: TransactionTitle | None = None
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("amount_rupees", mode="before")
    @classmethod
    def validate_amount(cls, value: Any) -> Decimal | None:
        if value is None:
            return None
        cents = rupees_to_paise(value)
        return Decimal(cents) / 100

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        for field in self.model_fields_set - {"notes"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class CategorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    type: CategoryType
    color: str
    is_archived: bool


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: TransactionType
    amount_paise: int
    amount_rupees: str
    category_id: uuid.UUID
    category: CategorySummary
    transaction_date: date
    title: str
    notes: str | None

    @classmethod
    def from_transaction(cls, transaction) -> "TransactionResponse":
        return cls(
            id=transaction.id,
            type=transaction.type,
            amount_paise=transaction.amount_paise,
            amount_rupees=f"{Decimal(transaction.amount_paise) / 100:.2f}",
            category_id=transaction.category_id,
            category=CategorySummary.model_validate(transaction.category),
            transaction_date=transaction.transaction_date,
            title=transaction.title,
            notes=transaction.notes,
        )


class PaginatedTransactionResponse(BaseModel):
    items: list[TransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
