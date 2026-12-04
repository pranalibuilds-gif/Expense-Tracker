import asyncio
import calendar
import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.core.security import hash_password
from app.models.budget import Budget
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, TransactionType
from app.models.user import User

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "DemoPass@123"
DEMO_NAME = "Demo User"
DEMO_NAMESPACE = uuid.UUID("cb6f4a1f-1175-4c7e-9892-2c7afeb96f66")
SYSTEM_CATEGORIES = (
    ("Salary", CategoryType.INCOME, "#16A34A", "wallet"),
    ("Freelance", CategoryType.INCOME, "#2563EB", "briefcase"),
    ("Food & Dining", CategoryType.EXPENSE, "#EA580C", "utensils"),
    ("Transport", CategoryType.EXPENSE, "#0891B2", "bus"),
    ("Bills & Utilities", CategoryType.EXPENSE, "#7C3AED", "receipt"),
    ("Rent", CategoryType.EXPENSE, "#DC2626", "home"),
    ("Shopping", CategoryType.EXPENSE, "#DB2777", "shopping-bag"),
    ("Entertainment", CategoryType.EXPENSE, "#9333EA", "film"),
    ("Health", CategoryType.EXPENSE, "#059669", "heart"),
    ("Other", CategoryType.EXPENSE, "#64748B", "tag"),
)
DEMO_CATEGORIES = (
    ("Groceries", CategoryType.EXPENSE, "#D6A94D", "shopping-basket"),
    ("Side projects", CategoryType.INCOME, "#6E9CE8", "laptop"),
)


def _recent_months(today: date) -> list[tuple[int, int]]:
    current_index = today.year * 12 + today.month - 1
    result = []
    for offset in range(5, -1, -1):
        year, month_index = divmod(current_index - offset, 12)
        result.append((year, month_index + 1))
    return result


def _transaction_day(year: int, month: int, preferred_day: int, today: date) -> date:
    last_day = calendar.monthrange(year, month)[1]
    day = min(preferred_day, last_day)
    if (year, month) == (today.year, today.month):
        day = min(day, today.day)
    return date(year, month, day)


def _transaction_id(key: str) -> uuid.UUID:
    return uuid.uuid5(DEMO_NAMESPACE, key)


async def _ensure_system_categories(db: AsyncSession) -> None:
    existing = (
        await db.execute(select(Category).where(Category.user_id.is_(None)))
    ).scalars().all()
    existing_keys = {(category.name, category.type) for category in existing}

    for name, category_type, color, icon in SYSTEM_CATEGORIES:
        if (name, category_type) not in existing_keys:
            db.add(
                Category(
                    user_id=None,
                    name=name,
                    type=category_type,
                    color=color,
                    icon=icon,
                    is_archived=False,
                )
            )
    await db.flush()


async def seed_system_categories(db: AsyncSession) -> None:
    """Keep global defaults available on fresh or migrated databases."""
    async with db.begin():
        await _ensure_system_categories(db)


async def _get_or_create_demo_category(
    db: AsyncSession,
    user_id: uuid.UUID,
    name: str,
    category_type: CategoryType,
    color: str,
    icon: str,
) -> Category:
    result = await db.execute(
        select(Category).where(
            Category.user_id == user_id,
            Category.name == name,
            Category.type == category_type,
        )
    )
    category = result.scalar_one_or_none()
    if category is None:
        category = Category(
            user_id=user_id,
            name=name,
            type=category_type,
            color=color,
            icon=icon,
            is_archived=False,
        )
        db.add(category)
        await db.flush()
    return category


async def _get_or_create_budget(
    db: AsyncSession,
    user_id: uuid.UUID,
    year_month: str,
    limit_paise: int,
) -> None:
    result = await db.execute(
        select(Budget.id).where(
            Budget.user_id == user_id,
            Budget.year_month == year_month,
        )
    )
    if result.scalar_one_or_none() is None:
        db.add(Budget(user_id=user_id, year_month=year_month, limit_paise=limit_paise))


async def _get_or_create_transaction(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    category: Category,
    transaction_type: TransactionType,
    amount_paise: int,
    title: str,
    notes: str,
    transaction_date: date,
    seed_key: str,
) -> None:
    transaction_id = _transaction_id(seed_key)
    if await db.get(Transaction, transaction_id) is None:
        db.add(
            Transaction(
                id=transaction_id,
                user_id=user_id,
                category_id=category.id,
                type=transaction_type,
                amount_paise=amount_paise,
                title=title,
                notes=notes,
                transaction_date=transaction_date,
            )
        )


async def seed_demo_data(db: AsyncSession) -> None:
    """Create missing demo rows without overwriting existing user data."""
    async with db.begin():
        await _ensure_system_categories(db)

        result = await db.execute(select(User).where(User.email == DEMO_EMAIL))
        demo_user = result.scalar_one_or_none()
        if demo_user is None:
            demo_user = User(
                email=DEMO_EMAIL,
                full_name=DEMO_NAME,
                password_hash=hash_password(DEMO_PASSWORD),
            )
            db.add(demo_user)
            await db.flush()

        demo_categories = {}
        for name, category_type, color, icon in DEMO_CATEGORIES:
            demo_categories[(name, category_type)] = await _get_or_create_demo_category(
                db,
                demo_user.id,
                name,
                category_type,
                color,
                icon,
            )

        system_result = await db.execute(select(Category).where(Category.user_id.is_(None)))
        system_categories = {
            (category.name, category.type): category
            for category in system_result.scalars().all()
        }
        salary = system_categories[("Salary", CategoryType.INCOME)]
        dining = system_categories[("Food & Dining", CategoryType.EXPENSE)]
        groceries = demo_categories[("Groceries", CategoryType.EXPENSE)]
        side_projects = demo_categories[("Side projects", CategoryType.INCOME)]

        today = date.today()
        for month_index, (year, month) in enumerate(_recent_months(today)):
            year_month = f"{year:04d}-{month:02d}"
            await _get_or_create_budget(
                db,
                demo_user.id,
                year_month,
                limit_paise=(12_000 + month_index * 500) * 100,
            )
            await _get_or_create_transaction(
                db,
                user_id=demo_user.id,
                category=salary,
                transaction_type=TransactionType.INCOME,
                amount_paise=(85_000 + month_index * 1_000) * 100,
                title=f"Monthly salary - {year_month}",
                notes="Regular monthly salary payment",
                transaction_date=_transaction_day(year, month, 2, today),
                seed_key=f"salary:{year_month}",
            )
            await _get_or_create_transaction(
                db,
                user_id=demo_user.id,
                category=groceries,
                transaction_type=TransactionType.EXPENSE,
                amount_paise=(5_200 + month_index * 250) * 100,
                title=f"Grocery run - {year_month}",
                notes="Weekly household groceries",
                transaction_date=_transaction_day(year, month, 12, today),
                seed_key=f"groceries:{year_month}",
            )
            await _get_or_create_transaction(
                db,
                user_id=demo_user.id,
                category=dining,
                transaction_type=TransactionType.EXPENSE,
                amount_paise=(2_200 + month_index * 100) * 100,
                title=f"Dining out - {year_month}",
                notes="Meals and coffee with friends",
                transaction_date=_transaction_day(year, month, 20, today),
                seed_key=f"dining:{year_month}",
            )
            if month_index in (1, 4):
                await _get_or_create_transaction(
                    db,
                    user_id=demo_user.id,
                    category=side_projects,
                    transaction_type=TransactionType.INCOME,
                    amount_paise=(8_500 + month_index * 300) * 100,
                    title=f"Freelance project - {year_month}",
                    notes="Payment for a completed side project",
                    transaction_date=_transaction_day(year, month, 7, today),
                    seed_key=f"side-project:{year_month}",
                )


async def main() -> None:
    async with async_session_maker() as db:
        await seed_demo_data(db)
    print(f"Demo data is ready. Sign in with {DEMO_EMAIL} / {DEMO_PASSWORD}.")


if __name__ == "__main__":
    asyncio.run(main())
