"""CMI on BIRD Mini-Dev (public benchmark), local model through Ollama.

Arms: bare (schema + question), catalog (top-3 definitions retrieved by embedding
similarity from the catalog of that database), oracle (the question's own
definition, an upper bound). The catalog of a database is the set of unique
"evidence" strings of its questions, so it always contains the needed definition.

Run: python harness_bird.py          (resumable)
     python harness_bird.py tabela   (summary of what is done)
"""
import json, math, os, random, re, sqlite3, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "dados", "minidev", "MINIDEV")
OUT = os.path.join(HERE, "results_bird.jsonl")
MODEL, EMB, K = "qwen2.5-coder:7b", "bge-m3", 3
ARMS = ("bare", "catalog", "oracle")
SYSTEM = ("You are a SQL generation engine for SQLite. Given a database schema and a question, "
          "output ONLY one valid SQLite SELECT query inside a ```sql fenced block.")


def api(path, body):
    req = urllib.request.Request("http://127.0.0.1:11434" + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=900).read())


def embed(texts):
    return api("/api/embed", {"model": EMB, "input": texts})["embeddings"]


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b))


def open_db(db):
    path = os.path.join(DATA, "dev_databases", db, db + ".sqlite").replace("\\", "/")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.text_factory = lambda b: b.decode("utf-8", "replace")
    return con


def schema(db):
    con = open_db(db)
    rows = con.execute("select sql from sqlite_master where type='table' and sql is not null "
                       "and name != 'sqlite_sequence'").fetchall()
    con.close()
    return "\n".join(r[0] for r in rows)


def run_sql(db, sql, limit=60):
    """Read-only execution of model output, limited to reads and to `limit` seconds."""
    con = open_db(db)
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
    con.set_authorizer(lambda action, *a: sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY)
    end = time.time() + limit
    con.set_progress_handler(lambda: time.time() > end, 10000)
    try:
        return set(con.execute(sql).fetchall())
    finally:
        con.close()


def generate(db_schema, question, definitions):
    user = f"Schema:\n{db_schema}\n\nQuestion: {question}\n"
    if definitions:
        user += ("\nCertified business definitions (use the ones that apply, ignore the others):\n"
                 + "\n".join(f"- {d}" for d in definitions) + "\n")
    r = api("/api/chat", {"model": MODEL, "stream": False, "keep_alive": "30m",
                          "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 600},
                          "messages": [{"role": "system", "content": SYSTEM},
                                       {"role": "user", "content": user}]})
    text = r["message"]["content"]
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.S | re.I)
    return (m.group(1) if m else text).strip().rstrip(";"), r.get("prompt_eval_count", 0)


def load():
    with open(os.path.join(DATA, "mini_dev_sqlite.json"), encoding="utf-8") as f:
        qs = json.load(f)
    random.Random(7).shuffle(qs)  # any partial run is a random sample
    return qs


def done_rows():
    if not os.path.exists(OUT):
        return []
    rows = []
    with open(OUT, encoding="utf-8") as f:
        for line in f:
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass  # line cut by a power off
    return rows


def main():
    qs = load()
    catalog = {}
    for q in qs:
        ev = q["evidence"].strip()
        if ev and ev not in catalog.setdefault(q["db_id"], []):
            catalog[q["db_id"]].append(ev)
    vectors = {db: embed(v) for db, v in catalog.items()}
    done = {(r["qid"], r["arm"]) for r in done_rows()}
    schemas = {}
    for q in qs[: int(os.environ.get("LIMIT_Q", "0")) or None]:
        db, qid = q["db_id"], q["question_id"]
        if all((qid, a) in done for a in ARMS):
            continue
        schemas.setdefault(db, schema(db))
        gold = run_sql(db, q["SQL"], limit=1800)  # some reference queries are slow
        qv = embed([q["question"]])[0]
        ranked = sorted(zip(catalog.get(db, []), vectors.get(db, [])), key=lambda c: -cos(qv, c[1]))
        ev = q["evidence"].strip()
        defs = {"bare": [], "catalog": [c[0] for c in ranked[:K]], "oracle": [ev] if ev else []}
        for arm in ARMS:
            if (qid, arm) in done:
                continue
            t0, sql, tokens, error = time.time(), "", 0, ""
            try:
                sql, tokens = generate(schemas[db], q["question"], defs[arm])
                ok = run_sql(db, sql) == gold
            except sqlite3.Error as e:
                ok, error = False, str(e)[:200]
            except sqlite3.Warning as e:
                ok, error = False, str(e)[:200]
            row = {"qid": qid, "db": db, "arm": arm, "ok": ok, "sql": sql, "error": error,
                   "retrieved_needed": ev in defs[arm], "prompt_tokens": tokens,
                   "seconds": round(time.time() - t0, 1)}
            with open(OUT, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(qid, db, arm, ok, row["seconds"], flush=True)


def table():
    by_q = {}
    for r in done_rows():
        by_q.setdefault(r["qid"], {})[r["arm"]] = r
    full = [v for v in by_q.values() if len(v) == len(ARMS)]
    n = len(full)
    print(f"perguntas completas: {n}")
    if not n:
        return
    for arm in ARMS:
        print(f"{arm:8s} {100 * sum(v[arm]['ok'] for v in full) / n:.1f}%")
    print(f"definicao certa recuperada no catalogo: {100 * sum(v['catalog']['retrieved_needed'] for v in full) / n:.1f}%")
    for a, b in (("catalog", "bare"), ("oracle", "bare")):
        win = sum(v[a]["ok"] and not v[b]["ok"] for v in full)
        loss = sum(v[b]["ok"] and not v[a]["ok"] for v in full)
        m = win + loss
        p = min(1.0, 2 * sum(math.comb(m, i) for i in range(min(win, loss) + 1)) / 2 ** m) if m else 1.0
        print(f"{a} x {b}: +{win} -{loss}, McNemar exato p={p:.4g}")


if __name__ == "__main__":
    table() if sys.argv[1:] == ["tabela"] else main()
