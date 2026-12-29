"""Chapter 1: build the client's messy legacy system.

Creates (in artifacts/legacy/):
  legacy.db                 one wide `jobs` table, exported from their old MS Access app
  exports/orders_2025.csv   order exports from the web shop, different column names
  exports/orders_2026.csv
  exports/technicians.csv   the HR spreadsheet of field technicians

The mess is on purpose: mixed date formats, free-text status, duplicated
customers with different spellings, amounts stored as text. Chapter 2 cleans it.

The bike manuals and warranty policy are in 01_legacy_data/client_docs/.

Run:  python 01_legacy_data/generate_legacy.py
"""

import csv
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.config import CLIENT_DOCS, LEGACY_DB, LEGACY_EXPORTS  # noqa: E402

random.seed(42)

# --- The customers who appear in the demo inbox and the eval set. ---
# Their facts must stay fixed so the agent's answers can be checked.
HERO_CUSTOMERS = [
    # name, email, phone, city, model, serial, install date
    ("Thomas Baker", "thomas.baker@example.com", "7700900123", "Manchester", "CX-100", "CX100-23117", date(2025, 2, 14)),
    ("Laura Bennett", "laura.bennett@example.com", "7700900214", "Leeds", "CX-200", "CX200-22058", date(2024, 1, 10)),
    ("Lucas Meyer", "lucas@meyerdeliveries.example", "7700900367", "Sheffield", "CX-200", "CX200-25211", date(2026, 3, 5)),
    ("Emily Carter", "emily.carter@example.com", "7700900418", "Manchester", "CX-300", "CX300-24390", date(2025, 11, 20)),
    ("Omar Haddad", "omar@haddadbakery.example", "7700900532", "Salford", "CX-100", "CX100-21876", date(2023, 6, 1)),
    ("Chloe Martin", "chloe.martin@example.com", "7700900641", "Salford", "CX-300", "CX300-25102", date(2026, 6, 18)),
    ("Marco Rossi", "marco@rossihotels.example", "7700900705", "Chester", "CX-100", "CX100-24555", date(2024, 12, 2)),
    ("Hannah Wright", "hannah.wright@example.com", "7700900776", "Liverpool", "CX-200", "CX200-24777", date(2025, 8, 25)),
    ("Peter Novak", "peter@novakfarmshop.example", "7700900829", "York", "CX-200", "CX200-23940", date(2024, 9, 12)),
    ("Sarah Collins", "sarah.collins@oakfieldcampus.example", "7700900854", "Manchester", "CX-300", "CX300-23011", date(2024, 5, 30)),
    ("Simon Walsh", "simon@walshcouriers.example", "7700900913", "Stockport", "CX-100", "CX100-25330", date(2026, 1, 15)),
    ("Nina Berg", "nina.berg@example.com", "7700900968", "Manchester", "CX-300", "CX300-25480", date(2026, 8, 2)),
]

# Orders for hero customers: order no, email, item, amount, status text, order date, expected, courier, tracking
HERO_ORDERS = [
    ("50412", "thomas.baker@example.com", "CX-100 brake pad set", 24, "Dispatched ", date(2026, 10, 15), date(2026, 10, 23), "ParcelFox", "7731904412"),
    ("50433", "emily.carter@example.com", "CX-300 spare battery", 420, "pending - awaiting stock", date(2026, 10, 12), date(2026, 10, 30), "", ""),
    ("50398", "omar@haddadbakery.example", "CX-100 bike (2 units)", 3700, "DELIVERD", date(2026, 9, 28), date(2026, 10, 10), "Northline", "NL88231"),
    ("50427", "marco@rossihotels.example", "CX-100 handlebar display", 95, "in transit", date(2026, 10, 14), date(2026, 10, 22), "Quickvan", "QV40019873"),
    ("50441", "sarah.collins@oakfieldcampus.example", "CX-300 charger", 65, "Cancelled by cust", date(2026, 10, 5), None, "", ""),
    ("50450", "simon@walshcouriers.example", "CX-200 rain cover", 140, "dispatched", date(2026, 10, 16), date(2026, 10, 24), "ParcelFox", "7731905588"),
    ("50455", "lucas@meyerdeliveries.example", "Chain lock 1.5 m", 80, "on hold - payment", date(2026, 10, 17), None, "", ""),
    ("50460", "chloe.martin@example.com", "CX-300 phone holder", 18, "Delivered", date(2026, 10, 2), date(2026, 10, 7), "Postbird", "PB221045678"),
]

# Past service jobs for hero bikes: serial, date, note, technician
HERO_SERVICE = [
    ("CX100-23117", date(2025, 2, 14), "Set up, brakes adjusted", "Ben Harris"),
    ("CX100-23117", date(2026, 4, 3), "Display dark - replaced under warranty", "Ben Harris"),
    ("CX200-22058", date(2024, 1, 10), "Set up with front box", "Callum Reid"),
    ("CX200-22058", date(2025, 5, 22), "Short range, battery measured, 84% left", "Callum Reid"),
    ("CX200-25211", date(2026, 3, 5), "Set up, front box fitted", "Callum Reid"),
    ("CX300-24390", date(2025, 11, 20), "Set up, folding shown", "Adam Fletcher"),
    ("CX100-21876", date(2023, 6, 1), "Set up at the bakery", "Ben Harris"),
    ("CX100-21876", date(2024, 11, 18), "Motor repair - NOT covered, water damage", "Rosa Marin"),
    ("CX200-24777", date(2025, 8, 25), "Set up, child seats fitted", "Callum Reid"),
    ("CX200-23940", date(2024, 9, 12), "Set up at the farm shop", "Callum Reid"),
    ("CX200-23940", date(2026, 2, 2), "Water in motor, dried. Rides through deep water - advised another road", "Callum Reid"),
    ("CX300-23011", date(2024, 5, 30), "Set up at the campus office", "Adam Fletcher"),
    ("CX300-25102", date(2026, 6, 18), "Set up", "Adam Fletcher"),
    ("CX100-25330", date(2026, 1, 15), "Set up at the depot", "Rosa Marin"),
    ("CX300-25480", date(2026, 8, 2), "Set up, 3rd floor flat", "Adam Fletcher"),
    ("CX100-24555", date(2024, 12, 2), "Set up at the hotel", "Rosa Marin"),
]

TECHNICIANS = [
    ("T01", "Ben Harris", "city;folding", "7700900011"),
    ("T02", "Callum Reid", "cargo", "7700900012"),
    ("T03", "Adam Fletcher", "folding;city", "7700900013"),
    ("T04", "Rosa Marin", "city;cargo", "7700900014"),
    ("T05", "Freya Lindholm", "cargo;folding", "7700900015"),
]

FIRST = ["Adam", "Alice", "Ben", "Clara", "Daniel", "Elena", "Finn", "Grace", "Harry", "Isabel",
         "Jack", "Julia", "Kevin", "Lena", "Martin", "Megan", "Oliver", "Paula", "Ryan", "Sophie"]
LAST = ["Adams", "Bell", "Campbell", "Dixon", "Evans", "Fischer", "Garcia", "Hughes", "Jansen", "Kelly",
        "Lopez", "Morgan", "Nielsen", "Owens", "Price", "Romano", "Schmidt", "Taylor", "Vega", "Young"]
CITIES = ["Manchester", "Manchester", "Manchester", "Salford", "Stockport", "Leeds", "Liverpool", "Sheffield", "York", "Chester"]
MODELS = {"CX-100": "CX100", "CX-200": "CX200", "CX-300": "CX300"}
ITEMS = ["{m} bike", "{m} brake pad set", "{m} charger", "{m} handlebar display", "{m} spare battery"]
STATUS_TEXT = ["Dispatched", "dispatched ", "DISPATCHED", "Delivered", "delivered", "DELIVERD", "dlvd",
               "in transit", "In-Transit", "pending", "Pending - awaiting stock", "cancelled", "on hold"]
COURIERS = ["ParcelFox", "Northline", "Quickvan", "Postbird", "Redbox Express"]
# 07700 900000 to 900999 is a range that is never given to real people.
FREE_PHONES = sorted({f"7700900{n:03d}" for n in range(100, 1000)} - {c[2] for c in HERO_CUSTOMERS})


def messy_date(d: date | None) -> str:
    """Write a date the way different clerks did over 15 years."""
    if d is None:
        return ""
    style = random.choice(["dmy_slash", "iso", "d_mon_y", "long", "dmy_dash"])
    if style == "dmy_slash":
        return d.strftime("%d/%m/%Y")
    if style == "iso":
        return d.isoformat()
    if style == "d_mon_y":
        return d.strftime("%d-%b-%Y")
    if style == "long":
        return d.strftime("%B %d %Y")
    return d.strftime("%d-%m-%y")


def messy_name(name: str) -> str:
    """The same customer typed differently each time."""
    first, last = name.split(" ", 1)
    return random.choice([name, name.upper(), name.lower() + " ", f"{first[0]}. {last}", f" {name}"])


def messy_phone(phone: str) -> str:
    return random.choice([phone, f"+44 {phone}", f"+44-{phone[:4]}-{phone[4:]}", f"0{phone}"])


def messy_amount(amount: int) -> str:
    return random.choice([str(amount), f"£{amount:,}", f"{amount}.00", f"GBP {amount}"])


def messy_order_no(number: str) -> str:
    return random.choice([number, f"ORD-{number}", f"ord{number}", f"#{number}"])


def random_date(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))


def build_filler_customers(n: int) -> list[tuple]:
    """Random customers so the database looks like 15 years of business."""
    customers, used = [], set()
    phones = random.sample(FREE_PHONES, n)
    serial_no = 10000
    while len(customers) < n:
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        if name in used:
            continue
        used.add(name)
        model = random.choice(list(MODELS))
        serial_no += random.randint(7, 90)
        email = f"{name.lower().replace(' ', '.')}{random.randint(1, 99)}@example.com" if random.random() > 0.2 else ""
        phone = phones[len(customers)]
        customers.append((name, email, phone, random.choice(CITIES), model,
                          f"{MODELS[model]}-{serial_no}", random_date(date(2011, 1, 1), date(2026, 9, 1))))
    return customers


def main() -> None:
    LEGACY_EXPORTS.mkdir(parents=True, exist_ok=True)
    if LEGACY_DB.exists():
        LEGACY_DB.unlink()

    con = sqlite3.connect(LEGACY_DB)
    # One wide table, everything as TEXT, like an MS Access export.
    con.execute("""
        CREATE TABLE jobs (
            JobID INTEGER PRIMARY KEY, JobType TEXT, CustName TEXT, Phone TEXT, Email TEXT, City TEXT,
            BikeModel TEXT, BikeSerial TEXT, InstallDate TEXT,
            OrderNo TEXT, OrderDate TEXT, OrderAmt TEXT, OrderStatus TEXT, ExpectedDelivery TEXT,
            Courier TEXT, Tracking TEXT, Item TEXT,
            ServiceDate TEXT, ServiceNote TEXT, Technician TEXT
        )""")

    all_customers = HERO_CUSTOMERS + build_filler_customers(150)
    by_email = {c[1]: c for c in HERO_CUSTOMERS}
    rows = []

    def add_row(cust, **fields):
        name, email, phone, city, model, serial, installed = cust
        row = {
            "JobType": fields.get("JobType"), "CustName": messy_name(name), "Phone": messy_phone(phone),
            "Email": email if random.random() > 0.1 or cust in HERO_CUSTOMERS else "",
            "City": random.choice([city, city.upper(), city + " "]),
            "BikeModel": random.choice([model, model.replace("-", ""), model.lower()]),
            "BikeSerial": serial, "InstallDate": messy_date(installed),
        }
        row.update(fields)
        rows.append(row)

    # 1. Installation job for every customer
    for cust in all_customers:
        add_row(cust, JobType=random.choice(["Install", "INSTALLATION", "install"]),
                ServiceDate=messy_date(cust[6]), ServiceNote="Installation",
                Technician=random.choice(TECHNICIANS)[1])

    # 2. Random service jobs and old orders for filler customers
    order_no = 30000
    techs = [t[1] for t in TECHNICIANS]
    for cust in all_customers[len(HERO_CUSTOMERS):]:
        for _ in range(random.randint(0, 3)):
            when = random_date(cust[6], date(2026, 10, 1))
            add_row(cust, JobType="Service", ServiceDate=messy_date(when), Technician=random.choice(techs),
                    ServiceNote=random.choice(["Brake pads replaced", "Short range, battery measured", "Display changed",
                                               "Noise - bolts tightened", "Annual maintenance", "Motor replaced"]))
        for _ in range(random.randint(0, 2)):
            order_no += random.randint(3, 40)
            when = random_date(date(2015, 1, 1), date(2025, 12, 31))
            add_row(cust, JobType="ORDER", OrderNo=messy_order_no(str(order_no)), OrderDate=messy_date(when),
                    OrderAmt=messy_amount(random.randint(4, 300) * 5), OrderStatus=random.choice(STATUS_TEXT[:7]),
                    Item=random.choice(ITEMS).format(m=cust[4]), Courier=random.choice(COURIERS),
                    ExpectedDelivery=messy_date(when + timedelta(days=6)), Tracking=str(random.randint(10**8, 10**9)))

    # 3. Hero service history and hero orders (the facts the demo relies on)
    serial_to_cust = {c[5]: c for c in HERO_CUSTOMERS}
    for serial, when, note, tech in HERO_SERVICE:
        if note.startswith("Set up"):
            continue  # already added in step 1
        add_row(serial_to_cust[serial], JobType="Service", ServiceDate=messy_date(when), ServiceNote=note, Technician=tech)
    for number, email, item, amount, status, ordered, expected, courier, tracking in HERO_ORDERS[:5]:
        add_row(by_email[email], JobType="ORDER", OrderNo=messy_order_no(number), OrderDate=messy_date(ordered),
                OrderAmt=messy_amount(amount), OrderStatus=status, ExpectedDelivery=messy_date(expected),
                Courier=courier, Tracking=tracking, Item=item)

    random.shuffle(rows)
    cols = ["JobType", "CustName", "Phone", "Email", "City", "BikeModel", "BikeSerial", "InstallDate", "OrderNo",
            "OrderDate", "OrderAmt", "OrderStatus", "ExpectedDelivery", "Courier", "Tracking", "Item",
            "ServiceDate", "ServiceNote", "Technician"]
    con.executemany(f"INSERT INTO jobs ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                    [[r.get(c, "") for c in cols] for r in rows])
    con.commit()
    con.close()

    # 4. Web-shop CSV exports: different headers, DD/MM/YYYY dates, some orders duplicated from legacy.db
    header = ["Order Number", "Customer", "Mobile", "E-mail", "Item", "Amount (GBP)", "Status", "Order Dt", "Exp. Delivery", "Courier", "Tracking"]
    shop_orders_2025, shop_orders_2026 = [], []
    for cust in random.sample(all_customers[len(HERO_CUSTOMERS):], 60):
        order_no += random.randint(3, 40)
        when = random_date(date(2025, 1, 1), date(2026, 10, 10))
        row = [f"ORD-{order_no}", cust[0], cust[2], cust[1], random.choice(ITEMS).format(m=cust[4]),
               random.randint(4, 300) * 5, random.choice(["Delivered", "Dispatched", "Pending"]),
               when.strftime("%d/%m/%Y"), (when + timedelta(days=6)).strftime("%d/%m/%Y"),
               random.choice(COURIERS), str(random.randint(10**8, 10**9))]
        (shop_orders_2025 if when.year == 2025 else shop_orders_2026).append(row)
    # Hero orders: the last 3 exist only in the CSV; two others are duplicated in both places.
    for number, email, item, amount, status, ordered, expected, courier, tracking in HERO_ORDERS[3:]:
        cust = by_email[email]
        shop_orders_2026.append([f"ORD-{number}", cust[0], cust[2], email, item, amount, status,
                                 ordered.strftime("%d/%m/%Y"), expected.strftime("%d/%m/%Y") if expected else "",
                                 courier, tracking])
    for name, data in [("orders_2025.csv", shop_orders_2025), ("orders_2026.csv", shop_orders_2026)]:
        with open(LEGACY_EXPORTS / name, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(data)

    with open(LEGACY_EXPORTS / "technicians.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Tech ID", "Name", "Skills", "Phone"])
        writer.writerows(TECHNICIANS)

    print(f"legacy.db: {len(rows)} rows in one wide `jobs` table -> {LEGACY_DB}")
    print(f"CSV exports: {len(shop_orders_2025)} + {len(shop_orders_2026)} shop orders, {len(TECHNICIANS)} technicians -> {LEGACY_EXPORTS}")
    print(f"Client docs (manuals + warranty): {', '.join(p.name for p in sorted(CLIENT_DOCS.glob('*.md')))}")


if __name__ == "__main__":
    main()
