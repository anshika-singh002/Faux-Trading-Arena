"""Database migrations: fresh install, upgrade of a pre-migration float database, and rollback."""
import sqlite3
from decimal import Decimal

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic import command
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.database import Base
from app.core.migrations import alembic_config, run_migrations
from app.models import Order, Position, Transaction, User

NOW = "2026-01-01 10:00:00"


def _engine(path):
    return create_async_engine(f"sqlite+aiosqlite:///{path}")


def _query(path, sql):
    con = sqlite3.connect(path)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


async def _make_legacy_database(path):
    """The schema as it was before migrations: float money, no alembic_version, no snapshots table."""
    engine = _engine(path)
    await run_migrations(engine, "0001_baseline")
    await engine.dispose()

    con = sqlite3.connect(path)
    con.execute("DROP TABLE alembic_version")
    con.execute("DROP TABLE portfolio_snapshots")
    con.execute(
        "INSERT INTO users (id,email,username,display_name,hashed_password,virtual_balance,level,xp,is_active,"
        "is_verified,is_admin,created_at,updated_at) VALUES ('u1','a@b.com','ann','Ann','x',?,1,0,1,0,0,?,?)",
        (9999959.696900755, NOW, NOW),
    )
    for oid, qty, price, total, fee in (
        ("o1", 10.0, 2600.199951171875, 26001.99951171875, 26.00199951171875),
        ("o2", 1e-12, None, 2.6e-09, 2.6e-12),                       # dust order from the old engine
    ):
        con.execute(
            "INSERT INTO orders (id,user_id,symbol,side,order_type,quantity,filled_quantity,price,stop_price,"
            "avg_fill_price,status,estimated_total,estimated_fees,created_at,updated_at,filled_at) "
            "VALUES (?,'u1','TCS','buy','market',?,?,NULL,NULL,?,'filled',?,?,?,?,?)",
            (oid, qty, qty, price, total, fee, NOW, NOW, NOW),
        )
    con.execute(
        "INSERT INTO transactions (id,order_id,user_id,symbol,side,quantity,price,fees,total,realized_pnl,created_at) "
        "VALUES ('t1','o1','u1','TCS','buy',10.0,2600.199951171875,26.00199951171875,26001.99951171875,NULL,?)",
        (NOW,),
    )
    for pid, symbol, qty, avg, basis in (
        ("p1", "TCS", 10.500000000001, 2600.199951171875, 27302.0994873),
        ("p2", "ITC", 5.551115123125783e-17, 310.0, 1.7e-14),       # floating-point ghost holding
    ):
        con.execute(
            "INSERT INTO positions (id,user_id,symbol,quantity,avg_cost,cost_basis,realized_pnl,created_at,updated_at) "
            "VALUES (?,'u1',?,?,?,?,0.0,?,?)",
            (pid, symbol, qty, avg, basis, NOW, NOW),
        )
    con.commit()
    con.close()


async def test_fresh_database_matches_the_models(tmp_path):
    engine = _engine(tmp_path / "fresh.db")
    await run_migrations(engine)
    async with engine.connect() as conn:
        diffs = await conn.run_sync(
            lambda c: compare_metadata(MigrationContext.configure(c, opts={"compare_type": True}), Base.metadata)
        )
    await engine.dispose()
    assert diffs == [], diffs      # a model change without a migration fails here
    assert not list(tmp_path.glob("*.bak-*"))        # nothing to back up on a new install


async def test_upgrading_a_float_database_keeps_the_data_exactly(tmp_path):
    path = tmp_path / "legacy.db"
    await _make_legacy_database(path)

    engine = _engine(path)
    await run_migrations(engine)
    async with AsyncSession(engine) as db:
        user = (await db.execute(select(User))).scalar_one()
        orders = {o.id: o for o in (await db.execute(select(Order))).scalars()}
        tx = (await db.execute(select(Transaction))).scalar_one()
        positions = (await db.execute(select(Position))).scalars().all()
    await engine.dispose()

    assert user.virtual_balance == Decimal("9999959.70") and user.username == "ann"
    assert orders["o1"].quantity == Decimal("10") and orders["o1"].avg_fill_price == Decimal("2600.2000")
    assert orders["o1"].estimated_total == Decimal("26002.00") and orders["o1"].price is None
    assert orders["o2"].quantity == Decimal("0.0001")               # dust order kept, at the minimum quantity
    assert tx.total == Decimal("26002.00") and tx.fees == Decimal("26.00") and tx.realized_pnl is None
    assert [p.symbol for p in positions] == ["TCS"]                 # ghost holding removed
    assert positions[0].quantity == Decimal("10.5") and positions[0].cost_basis == Decimal("27302.10")

    # stored as integers, with the table's safety rules intact
    assert _query(path, "SELECT typeof(virtual_balance), virtual_balance FROM users") == [("integer", 999995970)]
    orders_sql = _query(path, "SELECT sql FROM sqlite_master WHERE name='orders'")[0][0]
    for name in ("ck_order_side", "ck_order_type", "ck_order_status", "ck_order_qty_positive"):
        assert name in orders_sql
    indexes = {r[0] for r in _query(path, "SELECT name FROM sqlite_master WHERE type='index'")}
    assert {"ix_users_email", "ix_orders_user_id", "ix_positions_symbol", "ix_transactions_user_id"} <= indexes
    assert _query(path, "SELECT version_num FROM alembic_version") == [("0004_revoked_tokens",)]

    # the old database was backed up untouched
    (backup,) = tmp_path.glob("legacy.db.bak-*")
    assert _query(backup, "SELECT virtual_balance FROM users") == [(9999959.696900755,)]


async def test_running_migrations_again_changes_nothing(tmp_path):
    path = tmp_path / "again.db"
    await _make_legacy_database(path)
    engine = _engine(path)
    await run_migrations(engine)
    before = _query(path, "SELECT virtual_balance FROM users")
    await run_migrations(engine)
    await engine.dispose()
    assert _query(path, "SELECT virtual_balance FROM users") == before      # not scaled a second time
    assert len(list(tmp_path.glob("again.db.bak-*"))) == 1


async def test_downgrade_restores_decimal_values(tmp_path):
    path = tmp_path / "down.db"
    await _make_legacy_database(path)
    engine = _engine(path)
    await run_migrations(engine)
    async with engine.begin() as conn:
        await conn.run_sync(lambda c: command.downgrade(alembic_config(c), "0001_baseline"))
    await engine.dispose()
    (balance,), = _query(path, "SELECT virtual_balance FROM users")
    assert balance == pytest.approx(9999959.70)
    (price,), = _query(path, "SELECT avg_fill_price FROM orders WHERE id='o1'")
    assert price == pytest.approx(2600.2)
