import uuid
from collections.abc import AsyncIterator
from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, InvalidInputError, NotFoundError
from app.models.category import Category
from app.models.transaction import Transaction, TransactionType
from app.repositories.category_repo import CategoryRepository
from app.repositories.transaction_repo import TransactionRepository


class TransactionService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.categories = CategoryRepository(db)
        self.transactions = TransactionRepository(db)

    async def _validate_category(
        self,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        transaction_type: TransactionType,
        current_category_id: uuid.UUID | None = None,
    ) -> Category:
        category = await self.categories.get_for_user(category_id, user_id)
        if category is None:
            raise NotFoundError("Category not found")
        if category.type.value != transaction_type.value:
            raise InvalidInputError("Category type must match transaction type")
        if category.is_archived and category_id != current_category_id:
            raise ConflictError("Archived categories cannot be assigned to new transactions")
        return category

    async def create(
        self,
        user_id: uuid.UUID,
        *,
        transaction_type: TransactionType,
        amount_rupees: Decimal,
        category_id: uuid.UUID,
        transaction_date: date,
        title: str,
        notes: str | None,
    ) -> Transaction:
        await self._validate_category(user_id, category_id, transaction_type)
        amount_paise = int(amount_rupees * 100)
        transaction = Transaction(
            user_id=user_id,
            type=transaction_type,
            amount_paise=amount_paise,
            category_id=category_id,
            transaction_date=transaction_date,
            title=title.strip(),
            notes=notes,
        )
        await self.transactions.create(transaction)
        await self.db.commit()
        return transaction

    async def get(self, user_id: uuid.UUID, transaction_id: uuid.UUID) -> Transaction:
        transaction = await self.transactions.get_for_user(transaction_id, user_id)
        if transaction is None:
            raise NotFoundError("Transaction not found")
        return transaction

    async def list_paginated(self, user_id: uuid.UUID, **filters):
        return await self.transactions.list_paginated(user_id, **filters)

    def stream_for_export(
        self,
        user_id: uuid.UUID,
        **filters,
    ) -> AsyncIterator[Transaction]:
        return self.transactions.stream_for_export(user_id, **filters)

    async def update(
        self,
        user_id: uuid.UUID,
        transaction_id: uuid.UUID,
        values: dict,
    ) -> Transaction:
        transaction = await self.get(user_id, transaction_id)
        new_type = values.get("type", transaction.type)
        new_category_id = values.get("category_id", transaction.category_id)
        await self._validate_category(
            user_id,
            new_category_id,
            new_type,
            current_category_id=transaction.category_id,
        )
        if "amount_rupees" in values:
            values["amount_paise"] = int(values.pop("amount_rupees") * 100)
        for field, value in values.items():
            setattr(transaction, field, value)
        await self.db.flush()
        await self.db.refresh(transaction, attribute_names=["category"])
        await self.db.commit()
        return transaction

    async def delete(self, user_id: uuid.UUID, transaction_id: uuid.UUID) -> None:
        transaction = await self.get(user_id, transaction_id)
        await self.transactions.delete(transaction)
        await self.db.commit()
