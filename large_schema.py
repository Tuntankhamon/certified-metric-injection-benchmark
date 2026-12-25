"""Complex-schema condition: the 8 original tables plus 28 plausible distractor tables (summaries, budgets,
staging copies, look-alike columns). Ground truth is unchanged because it only reads the original tables.
Running this file builds bench_large.db and prints the number of tables."""
import os, random, shutil, sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "bench_large.db")

DISTRACTORS = {
    "sales_summary": "ss_nationkey, ss_month, ss_gross_revenue, ss_net_revenue, ss_margin",
    "revenue_forecast": "rf_nationkey, rf_segment, rf_quarter, rf_forecast_revenue",
    "budget_by_segment": "bs_segment, bs_year, bs_budget_revenue, bs_target_margin",
    "orders_archive": "oa_orderkey, oa_custkey, oa_orderdate, oa_orderstatus, oa_totalprice",
    "lineitem_staging": "ls_orderkey, ls_partkey, ls_suppkey, ls_quantity, ls_extendedprice, ls_discount, ls_returnflag",
    "customer_history": "ch_custkey, ch_nationkey, ch_mktsegment, ch_valid_from, ch_valid_to",
    "supplier_contract": "sc_suppkey, sc_partkey, sc_contract_cost, sc_valid_from",
    "price_list": "pl_partkey, pl_list_price, pl_currency, pl_valid_from",
    "discount_policy": "dp_mktsegment, dp_max_discount, dp_default_discount",
    "returns_log": "rl_orderkey, rl_linenumber, rl_reason, rl_return_date",
    "shipment": "sh_shipkey, sh_orderkey, sh_carrier, sh_status, sh_delivered_date",
    "invoice": "iv_invoicekey, iv_orderkey, iv_amount, iv_issued_date, iv_paid_date",
    "payment": "py_paymentkey, py_invoicekey, py_amount, py_method",
    "credit_note": "cn_creditkey, cn_invoicekey, cn_amount, cn_reason",
    "warehouse": "w_warehousekey, w_name, w_nationkey",
    "inventory_snapshot": "is_warehousekey, is_partkey, is_snapshot_date, is_qty, is_unit_cost",
    "sales_rep": "sr_repkey, sr_name, sr_nationkey",
    "account_assignment": "aa_custkey, aa_repkey, aa_since",
    "campaign": "cp_campaignkey, cp_segment, cp_budget, cp_start_date",
    "fx_rate": "fx_currency, fx_date, fx_rate_to_usd",
    "cost_center": "cc_key, cc_name, cc_type",
    "expense": "ex_expensekey, ex_cc_key, ex_amount, ex_date",
    "employee": "e_empkey, e_name, e_cc_key, e_hired_date",
    "support_ticket": "st_ticketkey, st_custkey, st_opened, st_status",
    "quality_inspection": "qi_key, qi_partkey, qi_suppkey, qi_result",
    "tax_table": "tx_nationkey, tx_rate, tx_valid_from",
    "order_priority_map": "opm_code, opm_label",
    "kpi_monthly_report": "kr_month, kr_kpi_name, kr_value, kr_source_system",
}

EXTRA_DESC = "".join(f"\n{t}({c})" for t, c in DISTRACTORS.items())


def large_schema_desc(base):
    marker = "\nThis is a SQLite database."
    assert marker in base
    return base.replace(marker, EXTRA_DESC + marker)


def build():
    shutil.copyfile(os.path.join(HERE, "bench.db"), DB)
    rnd = random.Random(11)
    db = sqlite3.connect(DB)
    for t, cols in DISTRACTORS.items():
        names = [c.strip() for c in cols.split(",")]
        db.execute(f"CREATE TABLE {t} ({cols})")
        db.executemany(f"INSERT INTO {t} VALUES ({','.join('?' * len(names))})",
                       [[rnd.randint(1, 500) for _ in names] for _ in range(50)])
    db.commit()
    n = db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    db.close()
    return n


if __name__ == "__main__":
    print("tables:", build())
