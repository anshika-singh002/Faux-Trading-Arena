
"""Add password reset fields to users."""

from alembic import op
import sqlalchemy as sa

revision = "0003_password_reset_fields"
down_revision = "0002_exact_money"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    # Add password_reset_token only if it doesn't exist
    if "password_reset_token" not in columns:
        op.add_column(
            "users",
            sa.Column(
                "password_reset_token",
                sa.String(length=64),
                nullable=True,
            ),
        )

    # Add password_reset_expires only if it doesn't exist
    if "password_reset_expires" not in columns:
        op.add_column(
            "users",
            sa.Column(
                "password_reset_expires",
                sa.DateTime(timezone=True),
                nullable=True,
            ),
        )

    # Refresh index information
    indexes = {
        index["name"]
        for index in sa.inspect(conn).get_indexes("users")
    }

    if "ix_users_password_reset_token" not in indexes:
        op.create_index(
            "ix_users_password_reset_token",
            "users",
            ["password_reset_token"],
            unique=False,
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    indexes = {
        index["name"]
        for index in inspector.get_indexes("users")
    }

    if "ix_users_password_reset_token" in indexes:
        op.drop_index(
            "ix_users_password_reset_token",
            table_name="users",
        )

    columns = {
        column["name"]
        for column in sa.inspect(conn).get_columns("users")
    }

    if "password_reset_expires" in columns:
        op.drop_column("users", "password_reset_expires")

    if "password_reset_token" in columns:
        op.drop_column("users", "password_reset_token")
