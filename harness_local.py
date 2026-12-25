import os
import re
import csv
import json
import time
import sqlite3

from openai import OpenAI
from questions import QUESTIONS
from catalog import detect_certified_metric

HERE = os.path.dirname(__file__)
ENV_PATH = os.path.join(os.path.dirname(HERE), ".env")
DB_PATH = os.path.join(HERE, "bench.db")

# gpt-4o-mini published pricing at time of experiment (USD per token)
PRICE_IN_PER_TOK = 0.150 / 1_000_000
PRICE_OUT_PER_TOK = 0.600 / 1_000_000

BASE_URL = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
MODEL = os.environ.get("LLM_MODEL", "qwen2.5-coder:7b")
client = OpenAI(base_url=BASE_URL, api_key=os.environ.get("OPENAI_API_KEY", "ollama"))
LIMIT = int(os.environ.get("LIMIT_Q", "0"))
OUT_TAG = os.environ.get("OUT_TAG", "local")

SCHEMA_DESC = """
Tables:
region(r_regionkey, r_name)
nation(n_nationkey, n_name, n_regionkey)
customer(c_custkey, c_name, c_nationkey, c_mktsegment, c_acctbal)
supplier(s_suppkey, s_name, s_nationkey, s_acctbal)
part(p_partkey, p_name, p_retailprice)
partsupp(ps_partkey, ps_suppkey, ps_availqty, ps_supplycost)
orders(o_orderkey, o_custkey, o_orderdate, o_orderstatus, o_totalprice)
lineitem(l_orderkey, l_partkey, l_suppkey, l_linenumber, l_quantity, l_extendedprice, l_discount, l_tax, l_returnflag, l_linestatus, l_shipdate)
This is a SQLite database. Market segments (c_mktsegment) are one of: AUTOMOBILE, BUILDING, FURNITURE, MACHINERY, HOUSEHOLD.
Nation names (n_name) follow the pattern '<REGION>_NATION_<n>', e.g. 'EUROPE_NATION_2'. Region names (r_name) are one of: AMERICA, EUROPE, ASIA, MIDDLE EAST, AFRICA.
""".strip()

GEN_SYSTEM = (
    "You are a SQL generation engine for a SQLite data warehouse. "
    "Given a database schema and a business question, output ONLY a single valid "
    "SQLite SELECT query that answers the question. "
    "Respond with the SQL inside a ```sql fenced code block and nothing else."
)

CRITIQUE_SYSTEM = (
    "You are a meticulous SQL reviewer. You will be given a database schema, a business "
    "question, and a candidate SQL query. Check the query for logical errors that would "
    "produce an incorrect result even though the query might run without a syntax error "
    "(wrong joins causing row duplication, wrong filter, wrong aggregation, wrong table). "
    "If the query is correct, respond with the SAME query unchanged. If it is wrong, respond "
    "with a CORRECTED query. In both cases respond with ONLY the final SQL inside a ```sql "
    "fenced code block and nothing else."
)


def extract_sql(text: str) -> str:
    m = re.search(r"```sql\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip().rstrip(";")
    m = re.search(r"```\s*(.*?)```", text, re.DOTALL)
    if m:
        return m.group(1).strip().rstrip(";")
    return text.strip().rstrip(";")


def call_model(messages):
    t0 = time.time()
    resp = client.chat.completions.create(
        model=MODEL, messages=messages, temperature=0,
    )
    latency = time.time() - t0
    content = resp.choices[0].message.content
    usage = resp.usage
    return content, usage.prompt_tokens, usage.completion_tokens, latency


def gen_sql(question, certified_hint=None):
    user_msg = f"Schema:\n{SCHEMA_DESC}\n\nQuestion: {question}\n"
    if certified_hint:
        user_msg += (
            f"\nA certified business metric applies to this question. "
            f"Definition: {certified_hint['description']}\n"
            f"Use exactly this validated SQL pattern, substituting the correct literal "
            f"value(s) for any {{param}} placeholder based on the question:\n"
            f"{certified_hint['sql_template']}\n"
        )
    messages = [
        {"role": "system", "content": GEN_SYSTEM},
        {"role": "user", "content": user_msg},
    ]
    content, pt, ct, lat = call_model(messages)
    return extract_sql(content), pt, ct, lat


def critique_sql(question, sql):
    user_msg = f"Schema:\n{SCHEMA_DESC}\n\nQuestion: {question}\n\nCandidate SQL:\n{sql}\n"
    messages = [
        {"role": "system", "content": CRITIQUE_SYSTEM},
        {"role": "user", "content": user_msg},
    ]
    content, pt, ct, lat = call_model(messages)
    return extract_sql(content), pt, ct, lat


def run_sql(sql):
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        return rows, None
    except Exception as e:
        return None, str(e)
    finally:
        conn.close()


def normalize(rows):
    if rows is None:
        return None
    out = []
    for row in rows:
        norm_row = []
        for v in row:
            if isinstance(v, float):
                norm_row.append(round(v, 1))
            else:
                norm_row.append(v)
        out.append(tuple(norm_row))
    return sorted(out)


def results_match(gt_rows, cand_rows):
    gt_n = normalize(gt_rows)
    cand_n = normalize(cand_rows)
    if gt_n == cand_n:
        return True
    # tolerance for single scalar float results (relative 0.5%)
    if gt_n and cand_n and len(gt_n) == 1 and len(cand_n) == 1 and len(gt_n[0]) == 1 and len(cand_n[0]) == 1:
        a, b = gt_n[0][0], cand_n[0][0]
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            if a == 0:
                return abs(b) < 1e-6
            return abs(a - b) / abs(a) < 0.005
    return False


def run_arm_bare(question):
    sql, pt, ct, lat = gen_sql(question)
    rows, err = run_sql(sql)
    return {
        "sql": sql, "error": err, "rows": rows,
        "prompt_tokens": pt, "completion_tokens": ct, "latency": lat, "calls": 1,
    }


def run_arm_critique(question):
    sql1, pt1, ct1, lat1 = gen_sql(question)
    sql2, pt2, ct2, lat2 = critique_sql(question, sql1)
    rows, err = run_sql(sql2)
    return {
        "sql": sql2, "error": err, "rows": rows,
        "prompt_tokens": pt1 + pt2, "completion_tokens": ct1 + ct2,
        "latency": lat1 + lat2, "calls": 2,
    }


def run_arm_certified(question):
    metric_name, spec = detect_certified_metric(question)
    sql1, pt1, ct1, lat1 = gen_sql(question, certified_hint=spec)
    sql2, pt2, ct2, lat2 = critique_sql(question, sql1)
    rows, err = run_sql(sql2)
    return {
        "sql": sql2, "error": err, "rows": rows, "metric_detected": metric_name,
        "prompt_tokens": pt1 + pt2, "completion_tokens": ct1 + ct2,
        "latency": lat1 + lat2, "calls": 2,
    }


ARMS = {"bare": run_arm_bare, "critique": run_arm_critique, "certified": run_arm_certified}


def main():
    log_rows = []
    for q in (QUESTIONS[:LIMIT] if LIMIT else QUESTIONS):
        gt_rows, gt_err = run_sql(q["gt_sql"])
        assert gt_err is None, f"Ground truth query failed for Q{q['id']}: {gt_err}"
        for arm_name, arm_fn in ARMS.items():
            print(f"Q{q['id']} [{arm_name}] ...", flush=True)
            result = arm_fn(q["q"])
            correct = (result["error"] is None) and results_match(gt_rows, result["rows"])
            log_rows.append({
                "question_id": q["id"],
                "question": q["q"],
                "arm": arm_name,
                "generated_sql": result["sql"],
                "error": result["error"],
                "correct": correct,
                "ground_truth": gt_rows,
                "returned": result["rows"],
                "prompt_tokens": result["prompt_tokens"],
                "completion_tokens": result["completion_tokens"],
                "latency_s": round(result["latency"], 3),
                "api_calls": result["calls"],
                "metric_detected": result.get("metric_detected"),
            })

    out_json = os.path.join(HERE, f"results_{OUT_TAG}.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(log_rows, f, indent=2, default=str)

    out_csv = os.path.join(HERE, f"results_{OUT_TAG}.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(log_rows[0].keys()))
        w.writeheader()
        for r in log_rows:
            w.writerow(r)

    print("\nSaved:", out_json, out_csv)


if __name__ == "__main__":
    main()
