from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, verify_csrf
from app.core.database import get_db
from app.models.user import User
from app.schemas.budget import BudgetResponse, BudgetUpdate, YearMonth
from app.schemas.transaction import rupees_to_paise
from app.services.budget_service import BudgetService

router = APIRouter(
    prefix="/budgets",
    tags=["budgets"],
    dependencies=[Depends(verify_csrf)],
)


@router.get("/{year_month}", response_model=BudgetResponse)
async def get_budget(
    year_month: YearMonth,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BudgetResponse:
    limit_paise, is_inherited = await BudgetService(db).resolve(user.id, year_month)
    return BudgetResponse.create(year_month, limit_paise, is_inherited)


@router.put("/{year_month}", response_model=BudgetResponse)
async def put_budget(
    year_month: YearMonth,
    payload: BudgetUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BudgetResponse:
    limit_paise = rupees_to_paise(payload.limit_rupees, allow_zero=True)
    saved_limit, is_inherited = await BudgetService(db).set_budget(
        user.id,
        year_month,
        limit_paise,
    )
    return BudgetResponse.create(year_month, saved_limit, is_inherited)
