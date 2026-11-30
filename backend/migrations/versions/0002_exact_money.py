"""Store money, prices and quantities as scaled integers instead of floating point.

Revision ID: 0002_exact_money
Revises: 0001_baseline

Each value is multiplied by 10^places and rounded to the nearest integer
(see app/core/money.py). The constants are repeated here on purpose: a migration
must keep meaning the same thing even if the application code changes later.

Data clean-up needed for the new precision (4-decimal quantities):
  * positions smaller than 0.0001 share (floating-point residue) are removed;
  * historical orders smaller than that are recorded as 0.0001, because an order
    quantity must stay positive.
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_exact_money"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None

# table -> column -> (decimal places, nullable)
COLUMNS = {
    "users": {"virtual_balance": (2, False)},
    "orders": {
        "quantity": (4, False), "filled_quantity": (4, False), "price": (4, True),
        "stop_price": (4, True), "avg_fill_price": (4, True),
        "estimated_total": (2, False), "estimated_fees": (2, False),
    },
    "transactions": {
        "quantity": (4, False), "price": (4, False), "fees": (2, False),
        "total": (2, False), "realized_pnl": (2, True),
    },
    "positions": {
        "quantity": (4, False), "avg_cost": (8, False),
        "cost_basis": (2, False), "realized_pnl": (2, False),
    },
    "portfolio_snapshots": {"total_value": (2, False), "cash": (2, False)},
}


def _check_constraints(table: str) -> list:
    """SQLite rebuilds a table to change a column type; named CHECKs must be restated or they are lost."""
    if table != "orders":
        return []
    return [
        sa.CheckConstraint("order_type IN ('market', 'limit', 'stop', 'stop_limit')", name="ck_order_type"),
        sa.CheckConstraint("side IN ('buy', 'sell')", name="ck_order_side"),
        sa.CheckConstraint(
            "status IN ('pending', 'open', 'partial', 'filled', 'cancelled', 'rejected', 'expired')",
            name="ck_order_status",
        ),
        sa.CheckConstraint("quantity > 0", name="ck_order_qty_positive"),
    ]


def _convert(table: str, columns: dict, new_type, old_type, expression: str) -> None:
    """Rewrite values with `expression` and change column types, in the order each direction needs."""
    sqlite = op.get_bind().dialect.name == "sqlite"
    to_integer = isinstance(new_type, sa.BigInteger)

    def rewrite() -> None:
        assignments = ", ".join(f"{c} = {expression.format(col=c, scale=10 ** p)}" for c, (p, _) in columns.items())
        op.execute(f"UPDATE {table} SET {assignments}")

    def retype() -> None:
        with op.batch_alter_table(table, table_args=_check_constraints(table), recreate="always") as batch:
            for column, (_, nullable) in columns.items():
                batch.alter_column(column, type_=new_type, existing_type=old_type, existing_nullable=nullable)

    if sqlite:
        # SQLite columns accept any number, so: scale up while still REAL; scale down only once REAL again
        steps = (rewrite, retype) if to_integer else (retype, rewrite)
        for step in steps:
            step()
        return

    for column, (places, nullable) in columns.items():
        using = expression.format(col=column, scale=10 ** places)
        op.alter_column(table, column, type_=new_type, existing_type=old_type, existing_nullable=nullable,
                        postgresql_using=using)


def upgrade() -> None:
    op.execute("DELETE FROM positions WHERE ROUND(CAST(quantity * 10000 AS NUMERIC)) <= 0")
    op.execute("UPDATE orders SET quantity = 0.0001 WHERE ROUND(CAST(quantity * 10000 AS NUMERIC)) < 1")
    for table, columns in COLUMNS.items():
        _convert(table, columns, sa.BigInteger(), sa.Float(), "ROUND(CAST({col} * {scale} AS NUMERIC))")


def downgrade() -> None:
    for table, columns in COLUMNS.items():
        _convert(table, columns, sa.Float(), sa.BigInteger(), "{col} / {scale}.0")
