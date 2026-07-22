"""
Builds a small synthetic database modeled on the TPC-H schema shape
(Region, Nation, Customer, Supplier, Part, PartSupp, Orders, LineItem).
Data is randomly generated (seeded) -- this is NOT the official TPC-H
generator/dataset, just a schema-alike synthetic testbed for the ablation.
"""
import sqlite3
import random
import os
from datetime import date, timedelta

random.seed(42)

DB_PATH = os.path.join(os.path.dirname(__file__), "bench.db")
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.executescript("""
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,
    r_name TEXT
);
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,
    n_name TEXT,
    n_regionkey INTEGER REFERENCES region(r_regionkey)
);
CREATE TABLE customer (
    c_custkey INTEGER PRIMARY KEY,
    c_name TEXT,
    c_nationkey INTEGER REFERENCES nation(n_nationkey),
    c_mktsegment TEXT,
    c_acctbal REAL
);
CREATE TABLE supplier (
    s_suppkey INTEGER PRIMARY KEY,
    s_name TEXT,
    s_nationkey INTEGER REFERENCES nation(n_nationkey),
    s_acctbal REAL
);
CREATE TABLE part (
    p_partkey INTEGER PRIMARY KEY,
    p_name TEXT,
    p_retailprice REAL
);
CREATE TABLE partsupp (
    ps_partkey INTEGER REFERENCES part(p_partkey),
    ps_suppkey INTEGER REFERENCES supplier(s_suppkey),
    ps_availqty INTEGER,
    ps_supplycost REAL,
    PRIMARY KEY (ps_partkey, ps_suppkey)
);
CREATE TABLE orders (
    o_orderkey INTEGER PRIMARY KEY,
    o_custkey INTEGER REFERENCES customer(c_custkey),
    o_orderdate TEXT,
    o_orderstatus TEXT,
    o_totalprice REAL
);
CREATE TABLE lineitem (
    l_orderkey INTEGER REFERENCES orders(o_orderkey),
    l_partkey INTEGER REFERENCES part(p_partkey),
    l_suppkey INTEGER REFERENCES supplier(s_suppkey),
    l_linenumber INTEGER,
    l_quantity REAL,
    l_extendedprice REAL,
    l_discount REAL,
    l_tax REAL,
    l_returnflag TEXT,
    l_linestatus TEXT,
    l_shipdate TEXT,
    PRIMARY KEY (l_orderkey, l_linenumber)
);
""")

REGIONS = ["AMERICA", "EUROPE", "ASIA", "MIDDLE EAST", "AFRICA"]
NATIONS_PER_REGION = 5
MKTSEGMENTS = ["AUTOMOBILE", "BUILDING", "FURNITURE", "MACHINERY", "HOUSEHOLD"]
ORDERSTATUS = ["O", "F", "P"]  # Open, Fulfilled, Partial
RETURNFLAG = ["R", "N", "A"]   # Returned, Not returned, Accepted
LINESTATUS = ["O", "F"]

for i, rname in enumerate(REGIONS):
    cur.execute("INSERT INTO region VALUES (?, ?)", (i, rname))

nation_id = 0
nation_ids_by_region = {}
for rkey, rname in enumerate(REGIONS):
    nation_ids_by_region[rkey] = []
    for j in range(NATIONS_PER_REGION):
        nname = f"{rname}_NATION_{j+1}"
        cur.execute("INSERT INTO nation VALUES (?, ?, ?)", (nation_id, nname, rkey))
        nation_ids_by_region[rkey].append(nation_id)
        nation_id += 1

N_CUSTOMERS = 500
N_SUPPLIERS = 50
N_PARTS = 300
N_ORDERS = 2500

all_nations = list(range(nation_id))

for c in range(N_CUSTOMERS):
    cur.execute(
        "INSERT INTO customer VALUES (?, ?, ?, ?, ?)",
        (c, f"Customer#{c:06d}", random.choice(all_nations),
         random.choice(MKTSEGMENTS), round(random.uniform(-999, 9999), 2)),
    )

for s in range(N_SUPPLIERS):
    cur.execute(
        "INSERT INTO supplier VALUES (?, ?, ?, ?)",
        (s, f"Supplier#{s:04d}", random.choice(all_nations), round(random.uniform(-999, 9999), 2)),
    )

for p in range(N_PARTS):
    cur.execute(
        "INSERT INTO part VALUES (?, ?, ?)",
        (p, f"Part#{p:05d}", round(random.uniform(1, 2000), 2)),
    )
    # each part supplied by 2-4 random suppliers
    for s in random.sample(range(N_SUPPLIERS), k=random.randint(2, 4)):
        cur.execute(
            "INSERT OR IGNORE INTO partsupp VALUES (?, ?, ?, ?)",
            (p, s, random.randint(0, 5000), round(random.uniform(1, 1800), 2)),
        )

start_date = date(2023, 1, 1)
for o in range(N_ORDERS):
    custkey = random.randint(0, N_CUSTOMERS - 1)
    odate = start_date + timedelta(days=random.randint(0, 900))
    status = random.choices(ORDERSTATUS, weights=[0.2, 0.6, 0.2])[0]
    cur.execute(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
        (o, custkey, odate.isoformat(), status, 0.0),  # totalprice filled after lineitems
    )
    n_lines = random.randint(1, 6)
    total = 0.0
    for ln in range(1, n_lines + 1):
        partkey = random.randint(0, N_PARTS - 1)
        cur.execute("SELECT ps_suppkey FROM partsupp WHERE ps_partkey=?", (partkey,))
        suppliers_for_part = [r[0] for r in cur.fetchall()]
        suppkey = random.choice(suppliers_for_part) if suppliers_for_part else random.randint(0, N_SUPPLIERS - 1)
        qty = random.randint(1, 50)
        cur.execute("SELECT p_retailprice FROM part WHERE p_partkey=?", (partkey,))
        base_price = cur.fetchone()[0]
        ext_price = round(base_price * qty, 2)
        discount = round(random.uniform(0, 0.1), 2)
        tax = round(random.uniform(0, 0.08), 2)
        shipdate = odate + timedelta(days=random.randint(1, 30))
        returnflag = random.choices(RETURNFLAG, weights=[0.08, 0.72, 0.20])[0]
        linestatus = random.choice(LINESTATUS)
        cur.execute(
            "INSERT INTO lineitem VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (o, partkey, suppkey, ln, qty, ext_price, discount, tax, returnflag, linestatus, shipdate.isoformat()),
        )
        total += ext_price * (1 - discount)
    cur.execute("UPDATE orders SET o_totalprice=? WHERE o_orderkey=?", (round(total, 2), o))

conn.commit()

counts = {}
for t in ["region", "nation", "customer", "supplier", "part", "partsupp", "orders", "lineitem"]:
    cur.execute(f"SELECT COUNT(*) FROM {t}")
    counts[t] = cur.fetchone()[0]

conn.close()
print("Database built at", DB_PATH)
print(counts)
