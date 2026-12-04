from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.analytics import DashboardResponse
from app.schemas.budget import YearMonth
from app.schemas.transaction import TransactionResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=DashboardResponse)
async def dashboard(
    month: YearMonth | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardResponse:
    selected_month = month or date.today().strftime("%Y-%m")
    result = await AnalyticsService(db).dashboard(user.id, selected_month)
    result["recent_transactions"] = [
        TransactionResponse.from_transaction(transaction)
        for transaction in result["recent_transactions"]
    ]
    return DashboardResponse.model_validate(result)
