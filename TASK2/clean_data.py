"""Clean a messy orders CSV, validate its schema and write a quality report."""
import argparse
import re
from datetime import datetime

import pandas as pd

REQUIRED = ["order_id", "customer_name", "email", "order_date", "amount", "quantity", "status"]
# Fixed illustrative exchange rates to USD, not live rates
RATES = {"$": 1.0, "USD": 1.0, "€": 1.10, "£": 1.27, "Rs": 1 / 280}
# Slash dates are read as day/month/year
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%B %d, %Y"]
STATUSES = {"shipped", "pending", "cancelled", "unknown"}
EMAIL = r"[^@\s]+@[^@\s]+\.[^@\s]+"


def parse_date(value):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except (ValueError, TypeError):
            pass
    return pd.NaT


def parse_amount(value):
    match = re.fullmatch(r"(\$|USD|€|£|Rs)\s*([\d,]+(?:\.\d+)?)", str(value))
    if not match:
        return None
    return round(float(match[2].replace(",", "")) * RATES[match[1]], 2)


def clean(raw):
    log = [f"Input rows: {len(raw)}"]
    df = raw.copy()
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    missing = set(REQUIRED) - set(df.columns)
    if missing:
        raise SystemExit(f"Schema error, missing columns: {sorted(missing)}")
    df = df[REQUIRED].apply(lambda col: col.str.strip()).replace("", pd.NA)
    log.append("Blank values per column: " + str(df.isna().sum().to_dict()))

    df["customer_name"] = (df["customer_name"].str.replace(r"\s+", " ", regex=True)
                           .str.title().fillna("Unknown"))
    df["email"] = df["email"].str.lower()
    bad_email = df["email"].notna() & ~df["email"].str.fullmatch(EMAIL, na=False)
    log.append(f"Invalid emails blanked: {bad_email.sum()}")
    df.loc[bad_email, "email"] = pd.NA
    df["email"] = df["email"].fillna("not_provided")
    df["status"] = df["status"].str.lower().fillna("unknown")

    df["order_date"] = pd.to_datetime(df["order_date"].apply(parse_date))
    df["amount_usd"] = pd.to_numeric(df.pop("amount").apply(parse_amount))
    qty = pd.to_numeric(df["quantity"], errors="coerce")
    bad_qty = qty.isna() | (qty <= 0) | (qty % 1 != 0)
    log.append(f"Missing/invalid quantities set to 1: {bad_qty.sum()}")
    df["quantity"] = qty.mask(bad_qty, 1)

    before = len(df)
    df = df.drop_duplicates()
    log.append(f"Exact duplicates removed: {before - len(df)}")

    # Rows that cannot be repaired are rejected, with the reason recorded
    checks = {
        "missing order_id": df["order_id"].isna(),
        "bad order_date": df["order_date"].isna(),
        "bad amount": df["amount_usd"].isna(),
        "unknown status": ~df["status"].isin(STATUSES),
    }
    reasons = pd.Series("", index=df.index)
    for reason, failed in checks.items():
        reasons[failed] += reason + "; "
        log.append(f"Rows failing '{reason}': {failed.sum()}")
    rejected = raw.loc[df.index[reasons != ""]].assign(reason=reasons[reasons != ""])
    df = df[reasons == ""]

    before = len(df)
    conflicts = df["order_id"].duplicated(keep="first")
    df = df[~conflicts]
    log.append(f"Repeated order IDs removed (first kept): {before - len(df)}")

    df = df.astype({"order_id": "string", "customer_name": "string", "email": "string",
                    "quantity": "int64", "amount_usd": "float64", "status": "category"})
    return df, rejected, log


def validate(df):
    return {
        "order_id is unique and present": df["order_id"].notna().all() and df["order_id"].is_unique,
        "order_id matches ORD-0000": df["order_id"].str.fullmatch(r"ORD-\d{4}").all(),
        "no null values": not df.isna().any().any(),
        "amount_usd is positive": (df["amount_usd"] > 0).all(),
        "quantity is positive": (df["quantity"] > 0).all(),
        "order_date not in the future": (df["order_date"] <= pd.Timestamp.today()).all(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", default="messy_data.csv")
    args = parser.parse_args()
    raw = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    df, rejected, log = clean(raw)
    results = validate(df)

    df.to_csv("clean_data.csv", index=False, date_format="%Y-%m-%d")
    rejected.to_csv("rejected_rows.csv", index=False)
    report = ["DATA VALIDATION REPORT", f"Run: {datetime.now():%Y-%m-%d %H:%M}", "", *log,
              f"Rejected rows: {len(rejected)}", f"Clean rows: {len(df)}", "", "Schema checks:"]
    report += [f"  [{'PASS' if ok else 'FAIL'}] {name}" for name, ok in results.items()]
    report += ["", "Column types:", df.dtypes.to_string()]
    text = "\n".join(report)
    with open("validation_report.txt", "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)
    if not all(results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
