import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.repositories.budget_repo import BudgetRepository


class BudgetService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.budgets = BudgetRepository(db)

    async def resolve(self, user_id: uuid.UUID, year_month: str) -> tuple[int, bool]:
        budget = await self.budgets.get_latest_at_or_before(user_id, year_month)
        if budget is None:
            return 0, False
        return budget.limit_paise, budget.year_month != year_month

    async def set_budget(
        self,
        user_id: uuid.UUID,
        year_month: str,
        limit_paise: int,
    ) -> tuple[int, bool]:
        budget = await self.budgets.get_explicit(user_id, year_month)
        if budget is None:
            try:
                await self.budgets.add(user_id, year_month, limit_paise)
            except IntegrityError:
                await self.db.rollback()
                raise ConflictError("Budget was updated concurrently; retry the request")
        else:
            budget.limit_paise = limit_paise
        await self.db.commit()
        return limit_paise, False
