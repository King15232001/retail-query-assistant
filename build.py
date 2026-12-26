import csv, sqlite3, random, datetime as dt, json
from pathlib import Path

r = random.Random(305)
cities = {
    "North": ["Jaipur", "Delhi"],
    "South": ["Bengaluru", "Chennai"],
    "West": ["Mumbai", "Pune"],
    "East": ["Kolkata", "Bhubaneswar"],
}
products = {
    "Paper": [
        ("Weekly planner", 3499),
        ("Drawing pad", 1799),
        ("Notebook set", 2199),
    ],
    "Writing": [("Fountain pen", 999), ("Highlighter kit", 799), ("Ink refill", 399)],
    "Bags": [("Canvas tote", 1899), ("Laptop bag", 4299)],
    "Art": [
        ("Brush set", 1499),
        ("Watercolours", 2499),
        ("Oil pastels", 1299),
    ],
}
db = sqlite3.connect("data/retail.db")
db.executescript(
    "DROP TABLE IF EXISTS orders; CREATE TABLE orders(id TEXT PRIMARY KEY,day TEXT,year INT,month INT,region TEXT,city TEXT,channel TEXT,category TEXT,product TEXT,units INT,gross INT,discount INT,status TEXT,revenue INT,cost INT,fees INT,profit INT);"
)
rows = []
for i in range(731):
    d = dt.date(2024, 1, 1) + dt.timedelta(i)
    y, m = d.year, d.month
    promo = m == 10 or (m == 11 and d.day <= 10) or (m == 8 and 9 <= d.day <= 16)
    volume = (
        21
        * (1.18 if y == 2025 else 1)
        * (1.28 if d.weekday() > 4 else 1)
        * (1.85 if promo else 1.25 if m == 12 else 1)
    )
    for _ in range(int(volume * r.uniform(0.72, 1.28))):
        zone = r.choices(list(cities), [26, 32, 28, 14])[0]
        city = r.choice(cities[zone])
        ch = r.choices(
            ["Website", "Marketplace", "Store"], [36, 42 if y == 2025 else 32, 24]
        )[0]
        cat = r.choices(list(products), [32, 29, 18, 21])[0]
        sku, price = r.choice(products[cat])
        price = round(price * 0.4)
        qty = r.choices([1, 2, 3], [84, 13, 3])[0]
        gross = qty * price
        rate = (
            r.choice([0, 0, 5, 10])
            + (10 if promo else 0)
            + (6 if ch == "Marketplace" else 0)
        )
        discount = round(gross * rate / 100)
        status = r.choices(
            ["Returned", "Cancelled", "Kept"],
            [
                2
                if ch == "Store"
                else 13
                if cat == "Bags" and ch == "Marketplace"
                else 6,
                1 if ch == "Store" else 4,
                90,
            ],
        )[0]
        rev = gross - discount if status == "Kept" else 0
        cost = (
            round(
                gross
                * {
                    "Paper": 0.64,
                    "Writing": 0.46,
                    "Art": 0.57,
                    "Bags": 0.69,
                }[cat]
            )
            if rev
            else 0
        )
        fees = (
            0
            if status == "Cancelled"
            else round(
                rev * {"Store": 0.01, "Website": 0.025, "Marketplace": 0.145}[ch]
            )
            + (0 if ch == "Store" else 69 if rev else 149)
        )
        rows.append(
            (
                f"PT{100001 + len(rows)}",
                d.isoformat(),
                y,
                m,
                zone,
                city,
                ch,
                cat,
                sku,
                qty,
                gross,
                discount,
                status,
                rev,
                cost,
                fees,
                rev - cost - fees,
            )
        )
db.executemany("INSERT INTO orders VALUES (" + ",".join("?" * 17) + ")", rows)
db.commit()
with open("data/orders.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow([x[1] for x in db.execute("select * from orders").description])
    w.writerows(rows)
sql = """SELECT year,month,region,channel,category,product,city,sum(revenue) revenue,sum(profit) profit,sum(status='Kept') orders,sum(status='Returned') returns FROM orders GROUP BY 1,2,3,4,5,6,7"""
data = list(db.execute(sql))
print(len(rows), len(data))
Path("index.html").write_text(
    Path("template.html")
    .read_text(encoding="utf8")
    .replace("DATASET", json.dumps(data, separators=(",", ":"))),
    encoding="utf8",
)
