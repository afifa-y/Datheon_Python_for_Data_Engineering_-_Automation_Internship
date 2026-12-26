# Database Auto-Ingestion & Upsert Engine

Loads the cleaned orders data into SQLite using SQLAlchemy.

## Run
```bash
pip install -r requirements.txt
python db_loader.py   # creates/updates orders.db
python verify.py      # runs checks and a summary query
```

## Tables
- `orders` (primary key `order_id`): the order data
- `load_runs` (primary key `run_id`): a log of each successful load

## Design
- Upsert: `ON CONFLICT(order_id) DO UPDATE`, only when values differ
- Batches of 50 inside one transaction, so a failed load saves nothing
- `verify.py` tests on a temporary copy, leaving `orders.db` untouched

SQLite only: PostgreSQL would need its own `insert` import and testing.
