"""Safe users table + role migration.

Revision ID: 0002_users
Revises: 0001_initial_schema
Create Date: 2026-12-11
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_users"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

USERS_TABLE = "users"
ROLE_CHECK_CONSTRAINT_NAME = "ck_users_role_valid"
EMAIL_UNIQUE_CONSTRAINT_NAME = "users_email_key"
PRIMARY_KEY_CONSTRAINT_NAME = "users_pkey"
ROLE_CHECK_SQL = "role IN ('admin', 'user')"


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table(USERS_TABLE):
        op.create_table(
            USERS_TABLE,
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("full_name", sa.String(length=100), nullable=False),
            sa.Column("email", sa.String(length=150), nullable=False),
            sa.Column("password_hash", sa.Text(), nullable=False),
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=False), server_default=sa.func.now(), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=False), server_default=sa.func.now(), nullable=True),
            sa.Column("role", sa.String(length=50), server_default=sa.text("'user'"), nullable=False),
            sa.PrimaryKeyConstraint("id", name=PRIMARY_KEY_CONSTRAINT_NAME),
            sa.UniqueConstraint("email", name=EMAIL_UNIQUE_CONSTRAINT_NAME),
            sa.CheckConstraint(ROLE_CHECK_SQL, name=ROLE_CHECK_CONSTRAINT_NAME),
        )
        return

    columns = {column["name"] for column in inspector.get_columns(USERS_TABLE)}
    role_added = "role" not in columns
    if role_added:
        op.add_column(
            USERS_TABLE,
            sa.Column("role", sa.String(length=50), server_default=sa.text("'user'"), nullable=False),
        )

    check_constraints = inspector.get_check_constraints(USERS_TABLE)
    check_names = {constraint.get("name") for constraint in check_constraints}
    if ROLE_CHECK_CONSTRAINT_NAME not in check_names:
        invalid_count = bind.scalar(
            sa.text(
                """
                SELECT COUNT(*) FROM users
                WHERE role IS NULL OR role NOT IN ('admin', 'user')
                """
            )
        )
        if invalid_count:
            raise RuntimeError(
                "Cannot add users.role check constraint: existing rows contain invalid role values."
            )
        op.create_check_constraint(ROLE_CHECK_CONSTRAINT_NAME, USERS_TABLE, ROLE_CHECK_SQL)


def downgrade() -> None:
    """Remove the added check only; never drop user data or the ``role`` column."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(USERS_TABLE):
        return
    check_names = {constraint.get("name") for constraint in inspector.get_check_constraints(USERS_TABLE)}
    if ROLE_CHECK_CONSTRAINT_NAME in check_names:
        op.drop_constraint(ROLE_CHECK_CONSTRAINT_NAME, USERS_TABLE, type_="check")
