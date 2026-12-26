"""Verify the database and test idempotency, updates and rollback on a temporary copy."""
import shutil
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, text

from db_loader import read_records, upsert


def scalar(engine, sql):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar()


def check(name, ok):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    return ok


records = read_records("clean_data.csv")
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / "test.db"
    shutil.copy("orders.db", copy)
    engine = create_engine(f"sqlite:///{copy}")
    count = "SELECT COUNT(*) FROM orders"
    results = [
        check("row count matches CSV", scalar(engine, count) == len(records)),
        check("primary key is unique", scalar(engine, "SELECT COUNT(DISTINCT order_id) FROM orders") == len(records)),
        check("rerun changes nothing", upsert(engine, records, "rerun") == 0),
    ]
    edited = {**records[0], "status": "cancelled" if records[0]["status"] != "cancelled" else "shipped"}
    results.append(check("edited row is updated", upsert(engine, [edited], "edit") == 1
                         and scalar(engine, count) == len(records)))

    new = {**records[0], "order_id": "ORD-9999"}
    broken = {**records[0], "order_id": "ORD-9998", "quantity": -1}
    try:
        upsert(engine, [new, broken], "broken", batch_size=1)
        rolled_back = False
    except Exception:
        rolled_back = scalar(engine, count) == len(records)
    results.append(check("failed load rolls back fully", rolled_back))
    engine.dispose()

print("\nOrders by status:")
engine = create_engine("sqlite:///orders.db")
with engine.connect() as conn:
    for row in conn.execute(text(
            "SELECT status, COUNT(*), ROUND(SUM(amount_usd), 2) FROM orders GROUP BY status")):
        print(f"  {row[0]:<10} {row[1]:>4}  ${row[2]:,.2f}")
raise SystemExit(0 if all(results) else 1)
