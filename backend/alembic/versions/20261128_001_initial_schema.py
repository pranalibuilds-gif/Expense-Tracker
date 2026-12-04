"""Create initial expense tracker schema.

Revision ID: 20261128_001
Revises:
Create Date: 2026-11-28
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "20261128_001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')
    op.execute(
        """
        DO $$ BEGIN
            CREATE TYPE category_type AS ENUM ('INCOME', 'EXPENSE');
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        """
    )
    op.execute(
        """
        DO $$ BEGIN
            CREATE TYPE transaction_type AS ENUM ('INCOME', 'EXPENSE');
        EXCEPTION WHEN duplicate_object THEN NULL;
        END $$;
        """
    )

    op.create_table(
        "users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "categories",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column(
            "type",
            postgresql.ENUM("INCOME", "EXPENSE", name="category_type", create_type=False),
            nullable=False,
        ),
        sa.Column("color", sa.String(length=7), nullable=False, server_default="#64748B"),
        sa.Column("icon", sa.String(length=50), nullable=False, server_default="tag"),
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "name",
            "type",
            name="uq_categories_user_name_type",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(
        "uq_system_categories_name_type",
        "categories",
        ["name", "type"],
        unique=True,
        postgresql_where=sa.text("user_id IS NULL"),
    )
    op.execute(
        """
        INSERT INTO categories (name, type, color, icon, is_archived)
        VALUES
            ('Salary', 'INCOME', '#16A34A', 'wallet', false),
            ('Freelance', 'INCOME', '#2563EB', 'briefcase', false),
            ('Food & Dining', 'EXPENSE', '#EA580C', 'utensils', false),
            ('Transport', 'EXPENSE', '#0891B2', 'bus', false),
            ('Bills & Utilities', 'EXPENSE', '#7C3AED', 'receipt', false),
            ('Rent', 'EXPENSE', '#DC2626', 'home', false),
            ('Shopping', 'EXPENSE', '#DB2777', 'shopping-bag', false),
            ('Entertainment', 'EXPENSE', '#9333EA', 'film', false),
            ('Health', 'EXPENSE', '#059669', 'heart', false),
            ('Other', 'EXPENSE', '#64748B', 'tag', false)
        ON CONFLICT DO NOTHING
        """
    )

    op.create_table(
        "budgets",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("year_month", sa.String(length=7), nullable=False),
        sa.Column("limit_paise", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("limit_paise >= 0", name="ck_budgets_limit_non_negative"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "year_month", name="uq_budgets_user_month"),
    )
    op.create_index("idx_budgets_user_month", "budgets", ["user_id", "year_month"], unique=False)

    op.create_table(
        "transactions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "type",
            postgresql.ENUM("INCOME", "EXPENSE", name="transaction_type", create_type=False),
            nullable=False,
        ),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount_paise > 0", name="ck_transactions_amount_positive"),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "idx_transactions_user_date",
        "transactions",
        ["user_id", sa.text("transaction_date DESC"), sa.text("id DESC")],
        unique=False,
    )
    op.create_index(
        "idx_transactions_user_category", "transactions", ["user_id", "category_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("idx_transactions_user_category", table_name="transactions")
    op.drop_index("idx_transactions_user_date", table_name="transactions")
    op.drop_table("transactions")

    op.drop_index("idx_budgets_user_month", table_name="budgets")
    op.drop_table("budgets")

    op.drop_index("uq_system_categories_name_type", table_name="categories")
    op.drop_constraint("uq_categories_user_name_type", "categories", type_="unique")
    op.drop_table("categories")

    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

    op.execute("DROP TYPE IF EXISTS transaction_type")
    op.execute("DROP TYPE IF EXISTS category_type")
