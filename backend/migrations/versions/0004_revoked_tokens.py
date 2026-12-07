"""Remember logged-out tokens across restarts."""

from alembic import op
import sqlalchemy as sa

revision = "0004_revoked_tokens"
down_revision = "0003_password_reset_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("revoked_tokens"):
        return
    op.create_table(
        "revoked_tokens",
        sa.Column("jti", sa.String(length=32), primary_key=True),
        sa.Column("expires_at", sa.Integer(), nullable=False),
    )
    op.create_index("ix_revoked_tokens_expires_at", "revoked_tokens", ["expires_at"])


def downgrade() -> None:
    op.drop_table("revoked_tokens")
