"""Create a reproducible, deliberately messy orders dataset (synthetic)."""
import csv
import random
from datetime import date, timedelta

random.seed(42)
rows = []
for i in range(1, 201):
    d = date(2026, 1, 1) + timedelta(days=random.randrange(330))
    amount = round(random.uniform(5, 2000), 2)
    rows.append({
        "Order ID": f"ORD-{i:04d}",
        " Customer Name": random.choice(["ali khan", "  SARA AHMED ", "John  Smith", "maria garcia"]),
        "Email": random.choice(["user@example.com", " User@Example.COM ", "bad-email", ""]),
        "Order Date": d.strftime(random.choice(["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%B %d, %Y"])),
        "Amount": random.choice([f"${amount:,.2f}", f"USD {amount}", f"€{amount}",
                                 f"£{amount}", f"Rs {amount * 280:,.0f}"]),
        "Quantity": random.choice(["1", "2", "3", "5", "", "-1"]),
        "Status": random.choice(["Shipped", "shipped ", "PENDING", "cancelled", ""]),
    })
rows[10]["Amount"] = ""
rows[20]["Order Date"] = "31/02/2026"
rows[30]["Order ID"] = ""
rows += random.sample(rows[40:], 15)

with open("messy_data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
