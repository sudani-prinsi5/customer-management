"""initial migration

Revision ID: 8ad708ff3ff4
Revises: 
Create Date: 2026-12-10 16:05:47.327245

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8ad708ff3ff4'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    user_role = sa.Enum(
        "ADMIN",
        "MANAGER",
        "EMPLOYEE",
        "VIEWER",
        name="user_role",
    )
    customer_status = sa.Enum(
        "ACTIVE",
        "INACTIVE",
        "PROSPECT",
        "BLOCKED",
        name="customerstatus",
        native_enum=False,
        create_constraint=True,
    )
    customer_source = sa.Enum(
        "WEBSITE",
        "REFERRAL",
        "LINKEDIN",
        "ADVERTISEMENT",
        "OTHER",
        name="customersource",
        native_enum=False,
        create_constraint=True,
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "customers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=False),
        sa.Column("company_name", sa.String(length=150), nullable=True),
        sa.Column("job_title", sa.String(length=100), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("status", customer_status, nullable=False),
        sa.Column("source", customer_source, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )


def downgrade() -> None:
    op.drop_table("customers")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
    sa.Enum(
        "ADMIN",
        "MANAGER",
        "EMPLOYEE",
        "VIEWER",
        name="user_role",
    ).drop(op.get_bind(), checkfirst=True)
