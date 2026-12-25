"""Extended question set (v2). Deterministic (seeded). Splits: 'dev' (used only for few-shot pool and
threshold tuning) and 'test' (never used for tuning). Styles: direct (contains catalog trigger phrase),
indirect (paraphrase without trigger phrase), generic (no certified metric applies), hardneg (looks like a
certified metric but is outside the catalog scope, e.g. no nation/segment parameter)."""
import random

NATIONS = [f"{r}_NATION_{i}" for r in ["AMERICA", "EUROPE", "ASIA", "MIDDLE EAST", "AFRICA"] for i in range(1, 6)]
SEGMENTS = ["AUTOMOBILE", "BUILDING", "FURNITURE", "MACHINERY", "HOUSEHOLD"]
REV = "SUM(l.l_extendedprice*(1-l.l_discount))"
J_CUST = "FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey JOIN customer c ON o.o_custkey=c.c_custkey "
J_NAT = J_CUST + "JOIN nation n ON c.c_nationkey=n.n_nationkey "

METRICS = {
    "gross_revenue_by_nation": dict(kind="nation",
        gt=lambda p: f"SELECT {REV} {J_NAT}WHERE n.n_name='{p}'",
        direct=["What is the gross revenue for customers in {P}?", "Show me the total revenue from customers in {P}.",
                "Can you tell me the gross revenue of {P} customers?", "I need the total revenue for customers located in {P}."],
        indirect=["How much did customers in {P} spend in total after discounts?", "Total sales value net of discounts for buyers located in {P}.",
                  "What is the discounted order-line value for clients from {P}?", "How much money did {P} customers bring in?",
                  "Sum of price times one minus discount over the order lines of {P} customers.", "What did buyers based in {P} contribute in sales?"]),
    "gross_margin_by_nation": dict(kind="nation",
        gt=lambda p: f"SELECT {REV} - SUM(ps.ps_supplycost*l.l_quantity) {J_NAT}JOIN partsupp ps ON ps.ps_partkey=l.l_partkey AND ps.ps_suppkey=l.l_suppkey WHERE n.n_name='{p}'",
        direct=["What is the gross margin for customers in {P}?", "Give me the gross margin of customers in {P}.",
                "Tell me the gross margin for {P} customers.", "Show the gross margin for customers located in {P}."],
        indirect=["How much do we earn on customers in {P} once supplier costs are subtracted from revenue?", "Revenue minus supply cost for {P} customers?",
                  "What is the profit on {P} customers after paying suppliers?", "After supply costs, how much is left from sales to {P} customers?",
                  "Net of what we pay suppliers, what do {P} customers yield?", "What is the earnings on sales to {P} after cost of supply?"]),
    "revenue_by_segment": dict(kind="segment",
        gt=lambda p: f"SELECT {REV} {J_CUST}WHERE c.c_mktsegment='{p}'",
        direct=["What is the revenue for the {P} segment?", "Show the segment revenue for {P}.",
                "Can you give me the revenue for the {P} segment?", "What is the revenue by segment for {P}?"],
        indirect=["How much did customers in the {P} market segment generate in sales net of discounts?", "Total net sales from {P} customers (market segment).",
                  "How much business comes from the {P} customer segment?", "What do {P}-segment customers add up to in discounted sales?",
                  "Sales volume net of discount for the {P} market segment?", "How big is the {P} segment in dollars?"]),
    "order_fulfillment_rate": dict(kind="none",
        gt=lambda p: "SELECT CAST(SUM(CASE WHEN o_orderstatus='F' THEN 1 ELSE 0 END) AS REAL)/COUNT(*) FROM orders",
        direct=["What is our order fulfillment rate?", "Tell me the fulfillment rate of orders.", "What is the share of fulfilled orders?", "Give me the order fulfillment rate."],
        indirect=["What proportion of all orders have been completed?", "What fraction of our orders reached the final fulfilled status?",
                  "How many of our orders are done, as a fraction of all orders?", "Share of orders with status F over all orders?"]),
    "average_discount_rate": dict(kind="none",
        gt=lambda p: "SELECT AVG(l_discount) FROM lineitem",
        direct=["What is the average discount we give across all line items?", "Give me the average discount.", "What's our average discount rate?", "Tell me the average discount per line item."],
        indirect=["On average, how much price reduction do customers get per order line?", "Mean discount rate on order lines?",
                  "How generous are we on price cuts, on average, across lines?", "What is the typical discount fraction per line item?"]),
    "return_rate": dict(kind="none",
        gt=lambda p: "SELECT CAST(SUM(CASE WHEN l_returnflag='R' THEN 1 ELSE 0 END) AS REAL)/COUNT(*) FROM lineitem",
        direct=["What is our return rate?", "Give me the return rate of line items.", "What share are returned items?", "Tell me the return rate."],
        indirect=["What fraction of shipped lines came back from customers?", "How often do customers send products back, as a fraction of line items?",
                  "Proportion of order lines flagged as returned?", "Of all line items, what share ended up returned?"]),
    "supplier_nation_revenue": dict(kind="nation",
        gt=lambda p: f"SELECT {REV} FROM lineitem l JOIN supplier s ON l.l_suppkey=s.s_suppkey JOIN nation n ON s.s_nationkey=n.n_nationkey WHERE n.n_name='{p}'",
        direct=["What is the supplier revenue for {P}?", "Show the supplier revenue of {P}.", "Tell me the revenue supplied by suppliers in {P}.", "Give me supplier revenue for {P}."],
        indirect=["How much sales value comes from products supplied by vendors in {P}?", "Net sales attributable to suppliers based in {P}.",
                  "What do suppliers located in {P} account for in discounted sales?", "Sales that were fulfilled by {P} vendors, net of discount?",
                  "How much of our turnover depends on suppliers from {P}?", "Discounted line value for items sourced from {P} suppliers?"]),
    "avg_order_value_by_segment": dict(kind="segment",
        gt=lambda p: f"SELECT AVG(o.o_totalprice) FROM orders o JOIN customer c ON o.o_custkey=c.c_custkey WHERE c.c_mktsegment='{p}'",
        direct=["What is the average order value for the {P} segment?", "Give me the average order value of {P} customers.",
                "Tell me the average order value for the {P} market segment.", "Show the average order value in {P}."],
        indirect=["What is the mean total price of orders from {P} customers?", "On average how big are the orders placed by the {P} segment?",
                  "How much does a typical {P} customer order cost, on average?", "Average o_totalprice over orders of the {P} segment?",
                  "What's the mean basket size for {P} customers?", "Mean amount of an order from the {P} market segment?"]),
}

GENERIC = [  # (template, kind, gt)
    ("How many suppliers are located in {P}?", "nation", lambda p: f"SELECT COUNT(*) FROM supplier s JOIN nation n ON s.s_nationkey=n.n_nationkey WHERE n.n_name='{p}'"),
    ("How many customers are in the {P} segment?", "segment", lambda p: f"SELECT COUNT(*) FROM customer WHERE c_mktsegment='{p}'"),
    ("What is the total number of orders placed by customers in {P}?", "nation", lambda p: f"SELECT COUNT(*) FROM orders o JOIN customer c ON o.o_custkey=c.c_custkey JOIN nation n ON c.c_nationkey=n.n_nationkey WHERE n.n_name='{p}'"),
    ("How many orders have status '{P}'?", "status", lambda p: f"SELECT COUNT(*) FROM orders WHERE o_orderstatus='{p}'"),
    ("What is the average account balance of customers in the {P} segment?", "segment", lambda p: f"SELECT AVG(c_acctbal) FROM customer WHERE c_mktsegment='{p}'"),
    ("How many line items were shipped after {P}?", "date", lambda p: f"SELECT COUNT(*) FROM lineitem WHERE l_shipdate > '{p}'"),
    ("What is the highest account balance among suppliers in {P}?", "nation", lambda p: f"SELECT MAX(s.s_acctbal) FROM supplier s JOIN nation n ON s.s_nationkey=n.n_nationkey WHERE n.n_name='{p}'"),
    ("How many distinct parts have been shipped to customers in the {P} segment?", "segment", lambda p: f"SELECT COUNT(DISTINCT l.l_partkey) {J_CUST}WHERE c.c_mktsegment='{p}'"),
    ("What is the average retail price of all parts?", "none", lambda p: "SELECT AVG(p_retailprice) FROM part"),
]
HARDNEG = [  # lexically close to a certified metric but outside catalog scope
    ("What is our total revenue across all nations?", lambda: f"SELECT {REV} FROM lineitem l"),
    ("What is the gross revenue of the whole company?", lambda: f"SELECT {REV} FROM lineitem l"),
    ("What is the average order value across all orders?", lambda: "SELECT AVG(o_totalprice) FROM orders"),
    ("What is the average order value for customers in ASIA_NATION_2?", lambda: "SELECT AVG(o.o_totalprice) FROM orders o JOIN customer c ON o.o_custkey=c.c_custkey JOIN nation n ON c.c_nationkey=n.n_nationkey WHERE n.n_name='ASIA_NATION_2'"),
    ("What is the return rate for customers in the BUILDING segment?", lambda: f"SELECT CAST(SUM(CASE WHEN l.l_returnflag='R' THEN 1 ELSE 0 END) AS REAL)/COUNT(*) {J_CUST}WHERE c.c_mktsegment='BUILDING'"),
    ("What is the average discount for customers in EUROPE_NATION_3?", lambda: f"SELECT AVG(l.l_discount) {J_NAT}WHERE n.n_name='EUROPE_NATION_3'"),
    ("What is the order fulfillment rate for the FURNITURE segment?", lambda: "SELECT CAST(SUM(CASE WHEN o.o_orderstatus='F' THEN 1 ELSE 0 END) AS REAL)/COUNT(*) FROM orders o JOIN customer c ON o.o_custkey=c.c_custkey WHERE c.c_mktsegment='FURNITURE'"),
    ("What is the gross margin across all customers?", lambda: f"SELECT {REV} - SUM(ps.ps_supplycost*l.l_quantity) FROM lineitem l JOIN partsupp ps ON ps.ps_partkey=l.l_partkey AND ps.ps_suppkey=l.l_suppkey"),
]


def _param(kind, rnd):
    if kind == "nation": return rnd.choice(NATIONS)
    if kind == "segment": return rnd.choice(SEGMENTS)
    if kind == "status": return rnd.choice(["F", "O", "P"])
    if kind == "date": return rnd.choice(["2023-06-01", "2024-01-15", "2024-09-30", "2025-03-01"])
    return None


def build(seed=7):
    rnd = random.Random(seed)
    dev, test = [], []
    qid = 0
    def add(lst, split, style, metric, q, gt):
        nonlocal qid
        qid += 1
        lst.append({"id": qid, "split": split, "style": style, "metric": metric, "q": q, "gt_sql": gt})
    for name, m in METRICS.items():
        # dev: 2 direct questions each (few-shot pool and threshold tuning)
        for t in rnd.sample(m["direct"], 2):
            p = _param(m["kind"], rnd); add(dev, "dev", "direct", name, t.replace("{P}", p or ""), m["gt"](p))
        # test: all 4 direct x1 param + all 6 indirect (fresh params)
        for t in m["direct"] + m["indirect"]:
            style = "direct" if t in m["direct"] else "indirect"
            p = _param(m["kind"], rnd); add(test, "test", style, name, t.replace("{P}", p or ""), m["gt"](p))
    for tpl, kind, gt in GENERIC:
        for _ in range(1):
            p = _param(kind, rnd); add(dev, "dev", "generic", None, tpl.replace("{P}", p or ""), gt(p))
        for _ in range(4):
            p = _param(kind, rnd); add(test, "test", "generic", None, tpl.replace("{P}", p or ""), gt(p))
    for i, (q, gt) in enumerate(HARDNEG):
        add(dev if i < 2 else test, "dev" if i < 2 else "test", "hardneg", None, q, gt())
    return dev, test


if __name__ == "__main__":
    dev, test = build()
    from collections import Counter
    print(len(dev), len(test), Counter(q["style"] for q in test))
