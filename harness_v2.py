"""Extended ablation (v2): 6 arms, local model via Ollama, resumable.
Arms: bare, critique, certified_kw (paper's keyword detector), certified_sem (embedding detector, bge-m3),
dail (DAIL-SQL-style: few-shot examples retrieved by embedding similarity from the dev pool),
din (DIN-SQL-style: schema linking + decomposition -> generation -> self-correction).
dail/din are simplified re-implementations of the published strategies, NOT the original systems."""
import os, sys, json, math, time, urllib.request
import harness_local as H
from catalog import CERTIFIED_METRICS, detect_certified_metric
from questions_v2 import build

if os.environ.get("SCHEMA") == "large":  # complex-schema condition (see large_schema.py)
    import large_schema
    H.DB_PATH = large_schema.DB
    H.SCHEMA_DESC = large_schema.large_schema_desc(H.SCHEMA_DESC)

OUT = os.path.join(H.HERE, f"results_v2_{H.OUT_TAG}.jsonl")
EMB_MODEL = "bge-m3"
ARMS_ALL = ["bare", "critique", "certified_kw", "certified_sem", "dail", "din"]
ARMS = os.environ.get("ARMS", ",".join(ARMS_ALL)).split(",")
SPLIT_LIMIT = int(os.environ.get("LIMIT_Q", "0"))

# the paper's catalog keys differ from questions_v2 metric names only by catalog names; map is identity
def embed(texts):
    req = urllib.request.Request("http://127.0.0.1:11434/api/embed", data=json.dumps({"model": EMB_MODEL, "input": texts}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=300).read())["embeddings"]

def cos(a, b):
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb)

DEV, TEST = build()
# metric prototypes: catalog description + trigger phrases only (no test/dev question text)
PROTO_TXT = {n: [s["description"]] + s["triggers"] for n, s in CERTIFIED_METRICS.items()}
_pe = {n: embed(t) for n, t in PROTO_TXT.items()}

def sem_scores(q_emb):
    return {n: max(cos(q_emb, e) for e in es) for n, es in _pe.items()}

dev_emb = embed([d["q"] for d in DEV])
def tune_threshold():
    best = (0, 0.5)
    for thr in [x / 100 for x in range(30, 90, 2)]:
        ok = 0
        for d, e in zip(DEV, dev_emb):
            sc = sem_scores(e); n = max(sc, key=sc.get)
            pred = n if sc[n] >= thr else None
            ok += (pred == d["metric"]) or (pred is None and d["metric"] is None)
        if ok > best[0]: best = (ok, thr)
    return best[1], best[0] / len(DEV)
THR, THR_ACC = tune_threshold()
print(f"semantic threshold tuned on dev: {THR} (dev detection acc {THR_ACC:.2f})", flush=True)

def detect_sem(q):
    e = embed([q])[0]; sc = sem_scores(e); n = max(sc, key=sc.get)
    return (n, CERTIFIED_METRICS[n]) if sc[n] >= THR else (None, None)

def arm_certified(q, detector):
    name, spec = detector(q)
    sql1, pt1, ct1, l1 = H.gen_sql(q, certified_hint=spec)
    sql2, pt2, ct2, l2 = H.critique_sql(q, sql1)
    rows, err = H.run_sql(sql2)
    return dict(sql=sql2, rows=rows, error=err, metric_detected=name, pt=pt1 + pt2, ct=ct1 + ct2, lat=l1 + l2, calls=2)

CUR = {}  # test item being answered, used only to remove leaked examples from the few-shot pool

def arm_dail(q, leak=lambda d: False, spec=None):
    qe = embed([q])[0]
    ranked = sorted(((d, e) for d, e in zip(DEV, dev_emb) if not leak(d)), key=lambda x: -cos(qe, x[1]))[:3]
    shots = "\n\n".join(f"Question: {d['q']}\nSQL: {d['gt_sql']}" for d, _ in ranked)
    user = f"Schema:\n{H.SCHEMA_DESC}\n\nSolved examples of similar questions:\n{shots}\n\nQuestion: {q}\n"
    if spec:  # same certified-metric block used by H.gen_sql
        user += (f"\nA certified business metric applies to this question. Definition: {spec['description']}\n"
                 f"Use exactly this validated SQL pattern, substituting the correct literal value(s) for any {{param}} "
                 f"placeholder based on the question:\n{spec['sql_template']}\n")
    content, pt, ct, lat = H.call_model([{"role": "system", "content": H.GEN_SYSTEM}, {"role": "user", "content": user}])
    sql = H.extract_sql(content); rows, err = H.run_sql(sql)
    return dict(sql=sql, rows=rows, error=err, pt=pt, ct=ct, lat=lat, calls=1)

def arm_din(q):
    link_sys = ("You are the schema-linking and decomposition module of a text-to-SQL system. Given the schema and a question, "
                "list the tables and columns needed, the joins, and decompose the question into short numbered sub-steps. Do not write the final SQL.")
    c1, p1, o1, l1 = H.call_model([{"role": "system", "content": link_sys}, {"role": "user", "content": f"Schema:\n{H.SCHEMA_DESC}\n\nQuestion: {q}"}])
    gen_user = f"Schema:\n{H.SCHEMA_DESC}\n\nQuestion: {q}\n\nAnalysis (tables, joins, sub-steps):\n{c1}\n"
    c2, p2, o2, l2 = H.call_model([{"role": "system", "content": H.GEN_SYSTEM}, {"role": "user", "content": gen_user}])
    sql1 = H.extract_sql(c2)
    rows1, err1 = H.run_sql(sql1)
    corr_user = f"Schema:\n{H.SCHEMA_DESC}\n\nQuestion: {q}\n\nCandidate SQL:\n{sql1}\n\nExecution result: {'ERROR: ' + err1 if err1 else str((rows1 or [])[:5])}\n"
    c3, p3, o3, l3 = H.call_model([{"role": "system", "content": H.CRITIQUE_SYSTEM}, {"role": "user", "content": corr_user}])
    sql = H.extract_sql(c3); rows, err = H.run_sql(sql)
    return dict(sql=sql, rows=rows, error=err, pt=p1 + p2 + p3, ct=o1 + o2 + o3, lat=l1 + l2 + l3, calls=3)

def arm_certified_dail(q):  # exploratory, added after seeing run1: leak-free few-shot plus certified injection, one call
    name, spec = detect_sem(q)
    r = arm_dail(q, lambda d: d["q"] == CUR["q"] or d["gt_sql"] == CUR["gt_sql"], spec)
    r["metric_detected"] = name
    return r

def arm_simple(fn):
    def f(q):
        r = fn(q); r["pt"], r["ct"], r["lat"], r["calls"] = r.pop("prompt_tokens"), r.pop("completion_tokens"), r.pop("latency"), r["calls"]; return r
    return f

RUN = {
    "bare": arm_simple(H.run_arm_bare), "critique": arm_simple(H.run_arm_critique),
    "certified_kw": lambda q: arm_certified(q, detect_certified_metric),
    "certified_sem": lambda q: arm_certified(q, detect_sem),
    "dail": arm_dail, "din": arm_din, "certified_dail": arm_certified_dail,
    # dail_clean: no example with the same question or the same gold SQL; dail_strict: no example of the same metric either
    "dail_clean": lambda q: arm_dail(q, lambda d: d["q"] == CUR["q"] or d["gt_sql"] == CUR["gt_sql"]),
    "dail_strict": lambda q: arm_dail(q, lambda d: d["q"] == CUR["q"] or d["gt_sql"] == CUR["gt_sql"] or (CUR["metric"] is not None and d["metric"] == CUR["metric"])),
}

def main():
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT, encoding="utf-8"):
            r = json.loads(line); done.add((r["id"], r["arm"]))
    tests = TEST[:SPLIT_LIMIT] if SPLIT_LIMIT else TEST
    for t in tests:
        gt_rows, gerr = H.run_sql(t["gt_sql"]); assert gerr is None, (t["id"], gerr)
        for arm in ARMS:
            if (t["id"], arm) in done: continue
            CUR.update(t)
            try:
                r = RUN[arm](t["q"])
            except Exception as ex:
                r = dict(sql="", rows=None, error=f"EXC {ex}", pt=0, ct=0, lat=0, calls=0)
            ok = r["error"] is None and H.results_match(gt_rows, r["rows"])
            rec = dict(id=t["id"], style=t["style"], metric=t["metric"], q=t["q"], arm=arm, correct=bool(ok), error=r["error"],
                       sql=r["sql"], detected=r.get("metric_detected"), pt=r["pt"], ct=r["ct"], lat=round(r["lat"], 2), calls=r["calls"])
            with open(OUT, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
            print(t["id"], arm, ok, f"{r['lat']:.0f}s", flush=True)

if __name__ == "__main__":
    main()
