from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.budget import Budget


class BudgetRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_explicit(self, user_id, year_month: str) -> Budget | None:
        result = await self.db.execute(
            select(Budget).where(
                Budget.user_id == user_id,
                Budget.year_month == year_month,
            )
        )
        return result.scalar_one_or_none()

    async def get_latest_at_or_before(self, user_id, year_month: str) -> Budget | None:
        result = await self.db.execute(
            select(Budget)
            .where(
                Budget.user_id == user_id,
                Budget.year_month <= year_month,
            )
            .order_by(Budget.year_month.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def add(self, user_id, year_month: str, limit_paise: int) -> Budget:
        budget = Budget(
            user_id=user_id,
            year_month=year_month,
            limit_paise=limit_paise,
        )
        self.db.add(budget)
        await self.db.flush()
        return budget
