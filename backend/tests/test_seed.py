from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.budget import Budget
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.user import User
from app.scripts.seed import DEMO_EMAIL, seed_demo_data


async def _count(db: AsyncSession, model, *conditions) -> int:
    statement = select(func.count()).select_from(model)
    if conditions:
        statement = statement.where(*conditions)
    return (await db.execute(statement)).scalar_one()


async def test_demo_seed_is_idempotent(db: AsyncSession) -> None:
    await seed_demo_data(db)
    user = (await db.execute(select(User).where(User.email == DEMO_EMAIL))).scalar_one()
    first_transaction_ids = set(
        (
            await db.execute(
                select(Transaction.id).where(Transaction.user_id == user.id)
            )
        ).scalars()
    )
    first_counts = (
        await _count(db, User, User.email == DEMO_EMAIL),
        await _count(db, Category, Category.user_id.is_(None)),
        await _count(db, Category, Category.user_id == user.id),
        await _count(db, Budget, Budget.user_id == user.id),
        await _count(db, Transaction, Transaction.user_id == user.id),
    )
    await db.commit()

    await seed_demo_data(db)

    second_transaction_ids = set(
        (
            await db.execute(
                select(Transaction.id).where(Transaction.user_id == user.id)
            )
        ).scalars()
    )
    second_counts = (
        await _count(db, User, User.email == DEMO_EMAIL),
        await _count(db, Category, Category.user_id.is_(None)),
        await _count(db, Category, Category.user_id == user.id),
        await _count(db, Budget, Budget.user_id == user.id),
        await _count(db, Transaction, Transaction.user_id == user.id),
    )

    assert first_counts == (1, 10, 2, 6, 20)
    assert second_counts == first_counts
    assert second_transaction_ids == first_transaction_ids
