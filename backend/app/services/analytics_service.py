import calendar
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import case, extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.category import Category
from app.models.transaction import Transaction, TransactionType
from app.repositories.budget_repo import BudgetRepository


def _month_start(year: int, month: int) -> date:
    return date(year, month, 1)


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def _previous_month(year: int, month: int) -> tuple[int, int]:
    if month == 1:
        return year - 1, 12
    return year, month - 1


class AnalyticsService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.budgets = BudgetRepository(db)

    async def dashboard(self, user_id: uuid.UUID, year_month: str) -> dict:
        year, month = (int(part) for part in year_month.split("-"))
        period_start = _month_start(year, month)
        period_end = _month_end(year, month)

        monthly_rows = await self.db.execute(
            select(
                Category.id,
                Category.name,
                Category.color,
                func.sum(
                    case(
                        (Transaction.type == TransactionType.INCOME, Transaction.amount_paise),
                        else_=0,
                    )
                ).label("income_paise"),
                func.sum(
                    case(
                        (Transaction.type == TransactionType.EXPENSE, Transaction.amount_paise),
                        else_=0,
                    )
                ).label("expense_paise"),
            )
            .join(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.transaction_date >= period_start,
                Transaction.transaction_date <= period_end,
            )
            .group_by(Category.id, Category.name, Category.color)
        )
        category_rows = list(monthly_rows.all())
        total_income = sum(int(row.income_paise or 0) for row in category_rows)
        total_expense = sum(int(row.expense_paise or 0) for row in category_rows)
        category_breakdown = [
            {
                "category_id": str(row.id),
                "name": row.name,
                "color": row.color,
                "total_spent_paise": int(row.expense_paise or 0),
                "total_spent_rupees": f"{Decimal(int(row.expense_paise or 0)) / 100:.2f}",
            }
            for row in sorted(
                (row for row in category_rows if int(row.expense_paise or 0) > 0),
                key=lambda row: int(row.expense_paise or 0),
                reverse=True,
            )
        ]

        trend_months: list[tuple[int, int]] = []
        cursor_year, cursor_month = year, month
        for _ in range(6):
            trend_months.append((cursor_year, cursor_month))
            cursor_year, cursor_month = _previous_month(cursor_year, cursor_month)
        trend_months.reverse()
        first_year, first_month = trend_months[0]
        trend_start = _month_start(first_year, first_month) if first_year >= 1 else date.min

        trend_rows = await self.db.execute(
            select(
                extract("year", Transaction.transaction_date).label("year"),
                extract("month", Transaction.transaction_date).label("month"),
                func.sum(
                    case(
                        (Transaction.type == TransactionType.INCOME, Transaction.amount_paise),
                        else_=0,
                    )
                ).label("income_paise"),
                func.sum(
                    case(
                        (Transaction.type == TransactionType.EXPENSE, Transaction.amount_paise),
                        else_=0,
                    )
                ).label("expense_paise"),
            )
            .where(
                Transaction.user_id == user_id,
                Transaction.transaction_date >= trend_start,
                Transaction.transaction_date <= period_end,
            )
            .group_by(
                extract("year", Transaction.transaction_date),
                extract("month", Transaction.transaction_date),
            )
        )
        totals_by_month = {
            (int(row.year), int(row.month)): (
                int(row.income_paise or 0),
                int(row.expense_paise or 0),
            )
            for row in trend_rows.all()
        }
        trend = [
            {
                "month": f"{trend_year:04d}-{trend_month:02d}",
                "income_paise": totals_by_month.get((trend_year, trend_month), (0, 0))[0],
                "expense_paise": totals_by_month.get((trend_year, trend_month), (0, 0))[1],
            }
            for trend_year, trend_month in trend_months
        ]

        recent_result = await self.db.execute(
            select(Transaction)
            .options(joinedload(Transaction.category))
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
            .limit(5)
        )
        recent_transactions = list(recent_result.scalars().all())

        year_month_key = f"{year:04d}-{month:02d}"
        budget = await self.budgets.get_latest_at_or_before(user_id, year_month_key)
        budget_limit = budget.limit_paise if budget is not None else 0
        is_inherited = budget is not None and budget.year_month != year_month_key
        remaining = budget_limit - total_expense
        percentage_used = round(total_expense * 100 / budget_limit, 2) if budget_limit else 0.0

        return {
            "month": year_month_key,
            "total_income_paise": total_income,
            "total_expense_paise": total_expense,
            "net_savings_paise": total_income - total_expense,
            "budget_limit_paise": budget_limit,
            "budget_remaining_paise": remaining,
            "budget_percentage_used": percentage_used,
            "is_over_budget": total_expense > budget_limit,
            "is_budget_inherited": is_inherited,
            "category_breakdown": category_breakdown,
            "six_month_trend": trend,
            "recent_transactions": recent_transactions,
        }
