# Certified Metrics Catalog: name -> {trigger phrases, SQL template with {param} placeholder}
# These are the author's own metric definitions, not reproductions of any
# copyrighted benchmark query text.

CERTIFIED_METRICS = {
    "gross_revenue_by_nation": {
        "triggers": ["gross revenue", "total revenue"],
        "needs_param": "nation",
        "sql_template": (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FROM lineitem l "
            "JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "JOIN nation n ON c.c_nationkey = n.n_nationkey "
            "WHERE n.n_name = '{param}'"
        ),
        "description": "Gross revenue for customers of a given nation = SUM(extendedprice * (1 - discount)) over their line items.",
    },
    "gross_margin_by_nation": {
        "triggers": ["gross margin"],
        "needs_param": "nation",
        "sql_template": (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) - SUM(ps.ps_supplycost * l.l_quantity) "
            "FROM lineitem l "
            "JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "JOIN nation n ON c.c_nationkey = n.n_nationkey "
            "JOIN partsupp ps ON ps.ps_partkey = l.l_partkey AND ps.ps_suppkey = l.l_suppkey "
            "WHERE n.n_name = '{param}'"
        ),
        "description": "Gross margin for a nation's customers = gross revenue minus supply cost (ps_supplycost * quantity), joined via matching partsupp records.",
    },
    "revenue_by_segment": {
        "triggers": ["revenue by segment", "revenue for", "segment revenue"],
        "needs_param": "segment",
        "sql_template": (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FROM lineitem l "
            "JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "WHERE c.c_mktsegment = '{param}'"
        ),
        "description": "Revenue attributable to customers of a given market segment.",
    },
    "order_fulfillment_rate": {
        "triggers": ["fulfillment rate", "fulfilled orders"],
        "needs_param": None,
        "sql_template": (
            "SELECT CAST(SUM(CASE WHEN o_orderstatus = 'F' THEN 1 ELSE 0 END) AS REAL) "
            "/ COUNT(*) FROM orders"
        ),
        "description": "Fraction of all orders whose status is 'F' (fulfilled).",
    },
    "average_discount_rate": {
        "triggers": ["average discount"],
        "needs_param": None,
        "sql_template": "SELECT AVG(l_discount) FROM lineitem",
        "description": "Average discount rate across all line items.",
    },
    "return_rate": {
        "triggers": ["return rate", "returned items"],
        "needs_param": None,
        "sql_template": (
            "SELECT CAST(SUM(CASE WHEN l_returnflag = 'R' THEN 1 ELSE 0 END) AS REAL) "
            "/ COUNT(*) FROM lineitem"
        ),
        "description": "Fraction of all line items flagged as returned ('R').",
    },
    "supplier_nation_revenue": {
        "triggers": ["supplier revenue", "revenue supplied by"],
        "needs_param": "nation",
        "sql_template": (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FROM lineitem l "
            "JOIN supplier s ON l.l_suppkey = s.s_suppkey "
            "JOIN nation n ON s.s_nationkey = n.n_nationkey "
            "WHERE n.n_name = '{param}'"
        ),
        "description": "Revenue attributed to suppliers located in a given nation.",
    },
    "avg_order_value_by_segment": {
        "triggers": ["average order value"],
        "needs_param": "segment",
        "sql_template": (
            "SELECT AVG(o.o_totalprice) FROM orders o "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "WHERE c.c_mktsegment = '{param}'"
        ),
        "description": "Average order total price for customers of a given market segment.",
    },
}


def detect_certified_metric(question: str):
    """Deterministic keyword-based detection (case-insensitive substring match)."""
    ql = question.lower()
    for name, spec in CERTIFIED_METRICS.items():
        for trig in spec["triggers"]:
            if trig in ql:
                return name, spec
    return None, None
