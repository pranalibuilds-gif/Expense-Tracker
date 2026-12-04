import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category, CategoryType
from app.models.transaction import Transaction


class CategoryRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_for_user(
        self,
        user_id: uuid.UUID,
        include_archived: bool = False,
    ) -> list[Category]:
        statement = select(Category).where(
            (Category.user_id.is_(None)) | (Category.user_id == user_id)
        )
        if not include_archived:
            statement = statement.where(Category.is_archived.is_(False))
        statement = statement.order_by(Category.user_id.is_not(None), Category.type, Category.name)
        result = await self.db.execute(statement)
        return list(result.scalars().all())

    async def get_for_user(
        self,
        category_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Category | None:
        result = await self.db.execute(
            select(Category).where(
                Category.id == category_id,
                (Category.user_id.is_(None)) | (Category.user_id == user_id),
            )
        )
        return result.scalar_one_or_none()

    async def find_name_conflict(
        self,
        name: str,
        category_type: CategoryType,
        user_id: uuid.UUID,
    ) -> bool:
        result = await self.db.execute(
            select(Category.id).where(
                Category.name == name,
                Category.type == category_type,
                (Category.user_id.is_(None)) | (Category.user_id == user_id),
            )
        )
        return result.scalar_one_or_none() is not None

    async def create(
        self,
        user_id: uuid.UUID,
        name: str,
        category_type: CategoryType,
        color: str,
        icon: str,
    ) -> Category:
        category = Category(
            user_id=user_id,
            name=name,
            type=category_type,
            color=color,
            icon=icon,
            is_archived=False,
        )
        self.db.add(category)
        await self.db.flush()
        return category

    async def transaction_count(self, category_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.count(Transaction.id)).where(Transaction.category_id == category_id)
        )
        return result.scalar_one()

    async def delete(self, category: Category) -> None:
        await self.db.delete(category)
        await self.db.flush()
