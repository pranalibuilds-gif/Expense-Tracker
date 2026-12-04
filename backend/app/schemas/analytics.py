from pydantic import BaseModel

from app.schemas.transaction import TransactionResponse


class CategorySpending(BaseModel):
    category_id: str
    name: str
    color: str
    total_spent_paise: int
    total_spent_rupees: str


class MonthlyTrend(BaseModel):
    month: str
    income_paise: int
    expense_paise: int


class DashboardResponse(BaseModel):
    month: str
    total_income_paise: int
    total_expense_paise: int
    net_savings_paise: int
    budget_limit_paise: int
    budget_remaining_paise: int
    budget_percentage_used: float
    is_over_budget: bool
    is_budget_inherited: bool
    category_breakdown: list[CategorySpending]
    six_month_trend: list[MonthlyTrend]
    recent_transactions: list[TransactionResponse]
