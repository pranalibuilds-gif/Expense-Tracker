import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.category import Category, CategoryType
from app.repositories.category_repo import CategoryRepository


class CategoryService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.categories = CategoryRepository(db)

    async def list_categories(
        self,
        user_id: uuid.UUID,
        include_archived: bool,
    ) -> list[Category]:
        return await self.categories.list_for_user(user_id, include_archived)

    async def create(
        self,
        user_id: uuid.UUID,
        *,
        name: str,
        category_type: CategoryType,
        color: str,
        icon: str,
    ) -> Category:
        normalized_name = name.strip()
        if await self.categories.find_name_conflict(normalized_name, category_type, user_id):
            raise ConflictError("A category with this name and type already exists")
        try:
            category = await self.categories.create(
                user_id, normalized_name, category_type, color, icon
            )
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise ConflictError("A category with this name and type already exists")
        return category

    async def update(
        self,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        values: dict,
    ) -> Category:
        category = await self.categories.get_for_user(category_id, user_id)
        if category is None or category.user_id is None:
            raise NotFoundError("Category not found")
        for field, value in values.items():
            if field == "name":
                value = value.strip()
                if await self.categories.find_name_conflict(value, category.type, user_id):
                    conflict = await self.categories.get_for_user(category_id, user_id)
                    if conflict is None or conflict.name != value:
                        raise ConflictError("A category with this name and type already exists")
            setattr(category, field, value)
        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise ConflictError("A category with this name and type already exists")
        await self.db.refresh(category)
        return category

    async def set_archived(
        self,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        is_archived: bool,
    ) -> Category:
        category = await self.categories.get_for_user(category_id, user_id)
        if category is None or category.user_id is None:
            raise NotFoundError("Category not found")
        category.is_archived = is_archived
        await self.db.commit()
        await self.db.refresh(category)
        return category

    async def delete(self, user_id: uuid.UUID, category_id: uuid.UUID) -> None:
        category = await self.categories.get_for_user(category_id, user_id)
        if category is None or category.user_id is None:
            raise NotFoundError("Category not found")
        if await self.categories.transaction_count(category_id):
            raise ConflictError("Category has transactions; archive it instead")
        await self.categories.delete(category)
        await self.db.commit()
