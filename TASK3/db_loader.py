"""Load clean_data.csv into SQLite with idempotent, transactional upserts."""
import argparse

import pandas as pd
from sqlalchemy import (CheckConstraint, Column, Date, DateTime, Float, Integer,
                        MetaData, String, Table, create_engine, func, or_)
from sqlalchemy.dialects.sqlite import insert

metadata = MetaData()

orders = Table(
    "orders", metadata,
    Column("order_id", String, primary_key=True),
    Column("customer_name", String, nullable=False),
    Column("email", String, nullable=False),
    Column("order_date", Date, nullable=False),
    Column("quantity", Integer, CheckConstraint("quantity > 0"), nullable=False),
    Column("status", String, nullable=False),
    Column("amount_usd", Float, CheckConstraint("amount_usd > 0"), nullable=False),
    Column("updated_at", DateTime, server_default=func.current_timestamp(), nullable=False),
)

load_runs = Table(
    "load_runs", metadata,
    Column("run_id", Integer, primary_key=True, autoincrement=True),
    Column("source_file", String, nullable=False),
    Column("rows_read", Integer, nullable=False),
    Column("rows_changed", Integer, nullable=False),
    Column("run_at", DateTime, server_default=func.current_timestamp(), nullable=False),
)


def read_records(path):
    df = pd.read_csv(path, dtype={"order_id": str})
    df["order_date"] = pd.to_datetime(df["order_date"], format="%Y-%m-%d").dt.date
    return df.astype(object).where(df.notna(), None).to_dict("records")


def upsert(engine, records, source, batch_size=50):
    """Upsert all records in ONE transaction: any error rolls back everything."""
    metadata.create_all(engine)
    stmt = insert(orders)
    fields = [c.name for c in orders.columns if c.name not in ("order_id", "updated_at")]
    stmt = stmt.on_conflict_do_update(
        index_elements=["order_id"],
        set_={**{f: stmt.excluded[f] for f in fields}, "updated_at": func.current_timestamp()},
        # Only touch rows whose values actually differ
        where=or_(*[orders.c[f].is_distinct_from(stmt.excluded[f]) for f in fields]),
    )
    changed = 0
    with engine.begin() as conn:
        for start in range(0, len(records), batch_size):
            changed += conn.execute(stmt, records[start:start + batch_size]).rowcount
        conn.execute(load_runs.insert().values(
            source_file=source, rows_read=len(records), rows_changed=changed))
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", default="clean_data.csv")
    parser.add_argument("--db", default="orders.db")
    args = parser.parse_args()
    records = read_records(args.csv)
    changed = upsert(create_engine(f"sqlite:///{args.db}"), records, args.csv)
    print(f"Read {len(records)} rows; inserted or updated {changed}.")


if __name__ == "__main__":
    main()
