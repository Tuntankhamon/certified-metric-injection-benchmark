"""Catalog drift experiment (no LLM). Each mutation simulates a way the certified catalog can fall out of
sync with the warehouse; each check is a cheap deterministic test. Reports which check catches what,
including the drift that no automatic check can see. Usage: python drift.py"""
import copy, hashlib, sqlite3
from catalog import CERTIFIED_METRICS

PARAMS = {"nation": "ASIA_NATION_2", "segment": "BUILDING", None: ""}


def load():
    src = sqlite3.connect("bench.db"); db = sqlite3.connect(":memory:"); src.backup(db); src.close()
    return db


def sql(spec):
    return spec["sql_template"].replace("{param}", PARAMS[spec["needs_param"]])


def value(db, spec):
    return db.execute(sql(spec)).fetchone()[0]


def schema(db):
    return {t: tuple((c[1], c[2]) for c in db.execute(f"PRAGMA table_info({t})"))
            for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def domains(db):  # values of the columns the catalog compares against literals
    cols = [("orders", "o_orderstatus"), ("lineitem", "l_returnflag"), ("customer", "c_mktsegment")]
    return {c: tuple(r[0] for r in db.execute(f"SELECT DISTINCT {c} FROM {t} ORDER BY 1")) for t, c in cols}


BASE = load()
APPROVED = {n: hashlib.sha256(s["sql_template"].encode()).hexdigest() for n, s in CERTIFIED_METRICS.items()}
BASE_SCHEMA, BASE_DOMAINS = schema(BASE), domains(BASE)
GOLDEN = {n: value(BASE, s) for n, s in CERTIFIED_METRICS.items()}


def check_execution(db, cat):  # every entry still runs and returns a value
    try:
        return any(value(db, s) is None for s in cat.values())
    except sqlite3.Error:
        return True


def check_golden(db, cat):  # entries re-run on the frozen fixture still give the approved value
    return any(abs(value(BASE, s) - GOLDEN[n]) > 1e-6 for n, s in cat.items())


def check_approval(db, cat):  # template text changed without a new approval
    return any(hashlib.sha256(s["sql_template"].encode()).hexdigest() != APPROVED[n] for n, s in cat.items())


def check_schema(db, cat):
    return schema(db) != BASE_SCHEMA


def check_contract(db, cat):  # data contract: literal domains, discount range, join key uniqueness
    try:
        bad_range = db.execute("SELECT COUNT(*) FROM lineitem WHERE l_discount < 0 OR l_discount > 1").fetchone()[0]
        dup = db.execute("SELECT COUNT(*) FROM (SELECT 1 FROM partsupp GROUP BY ps_partkey, ps_suppkey HAVING COUNT(*) > 1)").fetchone()[0]
        return domains(db) != BASE_DOMAINS or bad_range > 0 or dup > 0
    except sqlite3.Error:
        return True


CHECKS = dict(execution=check_execution, golden=check_golden, approval=check_approval, schema=check_schema, contract=check_contract)


def script(q):
    return lambda db, cat: db.executescript(q)


def edit_template(db, cat):
    s = cat["average_discount_rate"]; s["sql_template"] = "SELECT AVG(l_discount) FROM lineitem WHERE l_discount > 0"


MUTATIONS = [
    ("column renamed", script("ALTER TABLE lineitem RENAME COLUMN l_discount TO l_disc")),
    ("column added (new tax field)", script("ALTER TABLE lineitem ADD COLUMN l_surcharge REAL DEFAULT 0")),
    ("status code recoded F to C", script("UPDATE orders SET o_orderstatus='C' WHERE o_orderstatus='F'")),
    ("return flag gets a new value", script("UPDATE lineitem SET l_returnflag='X' WHERE rowid % 50 = 0")),
    ("discount now stored in percent", script("UPDATE lineitem SET l_discount = l_discount * 100")),
    ("duplicated supplier cost rows", script("CREATE TABLE p2 AS SELECT * FROM partsupp; INSERT INTO p2 SELECT * FROM partsupp LIMIT 200; DROP TABLE partsupp; ALTER TABLE p2 RENAME TO partsupp")),
    ("template edited without approval", edit_template),
    ("finance redefines margin, nothing else changes", lambda db, cat: None),
]


def main():
    clean = [n for n, f in CHECKS.items() if f(load(), CERTIFIED_METRICS)]
    print("# Catalog drift detection\n")
    print(f"False alarms on the unchanged warehouse: {clean or 'none'}\n")
    print("| mutation | " + " | ".join(CHECKS) + " | detected |\n|" + "---|" * (len(CHECKS) + 2))
    caught = 0
    for name, mutate in MUTATIONS:
        db, cat = load(), copy.deepcopy(CERTIFIED_METRICS)
        mutate(db, cat); db.commit()
        hits = [f(db, cat) for f in CHECKS.values()]
        caught += any(hits)
        print(f"| {name} | " + " | ".join("x" if h else "" for h in hits) + f" | {'yes' if any(hits) else 'NO'} |")
    print(f"\nDetected {caught} of {len(MUTATIONS)}.")


if __name__ == "__main__":
    main()
