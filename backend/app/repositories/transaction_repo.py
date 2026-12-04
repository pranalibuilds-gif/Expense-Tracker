import uuid
from collections.abc import AsyncIterator
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.category import Category
from app.models.transaction import Transaction, TransactionType


class TransactionRepository:
    SORT_COLUMNS = {
        "transaction_date": Transaction.transaction_date,
        "amount_paise": Transaction.amount_paise,
    }

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, transaction: Transaction) -> Transaction:
        self.db.add(transaction)
        await self.db.flush()
        await self.db.refresh(transaction, attribute_names=["category"])
        return transaction

    async def get_for_user(
        self,
        transaction_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Transaction | None:
        result = await self.db.execute(
            select(Transaction)
            .options(joinedload(Transaction.category))
            .where(Transaction.id == transaction_id, Transaction.user_id == user_id)
        )
        return result.scalar_one_or_none()

    def _filtered_statement(
        self,
        user_id: uuid.UUID,
        start_date: date | None,
        end_date: date | None,
        category_id: uuid.UUID | None,
        transaction_type: TransactionType | None,
        query: str | None,
    ):
        statement = select(Transaction).where(Transaction.user_id == user_id)
        if start_date is not None:
            statement = statement.where(Transaction.transaction_date >= start_date)
        if end_date is not None:
            statement = statement.where(Transaction.transaction_date <= end_date)
        if category_id is not None:
            statement = statement.where(Transaction.category_id == category_id)
        if transaction_type is not None:
            statement = statement.where(Transaction.type == transaction_type)
        if query:
            pattern = f"%{query.strip()}%"
            statement = statement.join(Category).where(
                or_(Transaction.title.ilike(pattern), Transaction.notes.ilike(pattern))
            )
        return statement

    async def list_paginated(
        self,
        user_id: uuid.UUID,
        *,
        start_date: date | None,
        end_date: date | None,
        category_id: uuid.UUID | None,
        transaction_type: TransactionType | None,
        query: str | None,
        sort_by: str,
        sort_order: str,
        page: int,
        page_size: int,
    ) -> tuple[list[Transaction], int]:
        filtered = self._filtered_statement(
            user_id, start_date, end_date, category_id, transaction_type, query
        )
        count_statement = select(func.count()).select_from(filtered.order_by(None).subquery())
        total = (await self.db.execute(count_statement)).scalar_one()

        statement = self._ordered_filtered_statement(
            filtered,
            sort_by=sort_by,
            sort_order=sort_order,
        ).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(statement)
        return list(result.scalars().unique().all()), total

    def _ordered_filtered_statement(
        self,
        filtered,
        *,
        sort_by: str,
        sort_order: str,
    ):
        sort_column = self.SORT_COLUMNS[sort_by]
        direction = sort_column.asc() if sort_order == "asc" else sort_column.desc()
        return filtered.options(joinedload(Transaction.category)).order_by(
            direction,
            Transaction.id.desc(),
        )

    async def stream_for_export(
        self,
        user_id: uuid.UUID,
        *,
        start_date: date | None,
        end_date: date | None,
        category_id: uuid.UUID | None,
        transaction_type: TransactionType | None,
        query: str | None,
        sort_by: str,
        sort_order: str,
    ) -> AsyncIterator[Transaction]:
        filtered = self._filtered_statement(
            user_id,
            start_date,
            end_date,
            category_id,
            transaction_type,
            query,
        )
        statement = self._ordered_filtered_statement(
            filtered,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        result = await self.db.stream(statement.execution_options(yield_per=500))
        try:
            async for transaction in result.scalars():
                yield transaction
        finally:
            await result.close()

    async def delete(self, transaction: Transaction) -> None:
        await self.db.delete(transaction)
        await self.db.flush()
