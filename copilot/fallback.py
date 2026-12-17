"""Deterministic rule-based fallback engine (offline demo mode).

This is NOT an LLM. It pattern-matches common single-intent business
questions and emits equivalent SQLite SQL, so the project runs and can be
evaluated end-to-end without any API key. Questions outside its patterns
raise UnsupportedQuestion instead of guessing. Set GEMINI_API_KEY to use
the real LLM path (see engine.py).
"""
import re


class UnsupportedQuestion(Exception):
    pass


def _top_n(q, default=5):
    m = re.search(r"top\s+(\d+)", q)
    return int(m.group(1)) if m else default


def _year(q):
    m = re.search(r"\b(20\d{2})\b", q)
    return int(m.group(1)) if m else None


# Ordered rules: (regex, sql-or-callable). First match wins, so specific
# intents are listed before generic ones.
def generate_sql(question: str) -> str:
    q = " " + question.strip().lower().rstrip("?") + " "
    year = _year(q)

    def has(*words):
        return all(w in q for w in words)

    # --- complex / multi-step: explicitly unsupported offline ---
    if "month-over-month" in q or "growth" in q:
        raise UnsupportedQuestion(
            "Month-over-month growth needs a window-function query; "
            "the offline fallback does not compose those. Use Gemini mode."
        )
    if "more than the average" in q and "review" in q:
        raise UnsupportedQuestion(
            "Multi-condition question (spend vs average AND review score) "
            "is beyond the offline fallback. Use Gemini mode."
        )

    # --- delivery performance ---
    if has("on time") or has("on-time"):
        return ("SELECT ROUND(100.0*SUM(CASE WHEN order_delivered_customer_date "
                "<= order_estimated_delivery_date THEN 1 ELSE 0 END)/COUNT(*),2) "
                "AS on_time_pct FROM orders WHERE order_status='delivered' "
                "AND order_delivered_customer_date IS NOT NULL")
    if has("late") and has("order"):
        return ("SELECT COUNT(*) AS late_orders FROM orders "
                "WHERE order_status='delivered' "
                "AND order_delivered_customer_date > order_estimated_delivery_date")
    if has("delivery time") or has("days") and has("deliver"):
        return ("SELECT ROUND(AVG(julianday(order_delivered_customer_date)"
                "-julianday(order_purchase_timestamp)),2) AS avg_delivery_days "
                "FROM orders WHERE order_status='delivered' "
                "AND order_delivered_customer_date IS NOT NULL")
    if has("cancellation rate") or has("cancelled") and has("percent"):
        return ("SELECT ROUND(100.0*SUM(CASE WHEN order_status='canceled' "
                "THEN 1 ELSE 0 END)/COUNT(*),2) AS cancellation_rate_pct FROM orders")

    # --- reviews ---
    if has("states") and has("review") and ("below" in q or "under" in q):
        m = re.search(r"(?:below|under)\s+(\d+(?:\.\d+)?)", q)
        threshold = m.group(1) if m else "4"
        return ("SELECT c.customer_state, ROUND(AVG(r.review_score),2) AS avg_score "
                "FROM reviews r JOIN orders o ON o.order_id=r.order_id "
                "JOIN customers c ON c.customer_id=o.customer_id "
                f"GROUP BY c.customer_state HAVING AVG(r.review_score)<{threshold} "
                "ORDER BY avg_score")
    if has("percentage") and has("5-star"):
        return ("SELECT ROUND(100.0*SUM(CASE WHEN review_score=5 THEN 1 ELSE 0 END)"
                "/COUNT(*),2) AS pct_5_star FROM reviews")
    if has("distribution") and has("review"):
        return ("SELECT review_score, COUNT(*) AS reviews FROM reviews "
                "GROUP BY review_score ORDER BY review_score")
    if has("average review") or has("avg review"):
        return "SELECT ROUND(AVG(review_score),2) AS avg_review_score FROM reviews"

    # --- customers ---
    if has("repeat customer"):
        repeat = ("(SELECT c.customer_unique_id FROM orders o "
                  "JOIN customers c ON c.customer_id=o.customer_id "
                  "GROUP BY c.customer_unique_id HAVING COUNT(*)>1)")
        if "percentage" in q or "percent" in q or "%" in q:
            return ("SELECT ROUND(100.0*(SELECT COUNT(*) FROM " + repeat + ")/"
                    "(SELECT COUNT(DISTINCT customer_unique_id) FROM customers),2) "
                    "AS repeat_customer_pct")
        return f"SELECT COUNT(*) AS repeat_customers FROM {repeat}"
    if has("cities") and has("order"):
        return ("SELECT c.customer_city, COUNT(*) AS orders FROM orders o "
                "JOIN customers c ON c.customer_id=o.customer_id "
                f"GROUP BY c.customer_city ORDER BY orders DESC LIMIT {_top_n(q)}")
    if has("states") and has("revenue"):
        return ("SELECT c.customer_state, ROUND(SUM(p.payment_value),2) AS revenue "
                "FROM payments p JOIN orders o ON o.order_id=p.order_id "
                "JOIN customers c ON c.customer_id=o.customer_id "
                "WHERE o.order_status='delivered' GROUP BY c.customer_state "
                f"ORDER BY revenue DESC LIMIT {_top_n(q)}")
    if has("states") and has("order"):
        return ("SELECT c.customer_state, COUNT(*) AS orders FROM orders o "
                "JOIN customers c ON c.customer_id=o.customer_id "
                f"GROUP BY c.customer_state ORDER BY orders DESC LIMIT {_top_n(q)}")

    # --- products / categories ---
    if has("categor") and (has("most") or has("top")) and has("revenue"):
        return ("SELECT t.product_category_name_english AS category, "
                "ROUND(SUM(i.price),2) AS item_revenue FROM order_items i "
                "JOIN products pr ON pr.product_id=i.product_id "
                "JOIN category_translation t "
                "ON t.product_category_name=pr.product_category_name "
                "GROUP BY category ORDER BY item_revenue DESC LIMIT 1")
    if has("categor") and has("items sold"):
        return ("SELECT t.product_category_name_english AS category, "
                "COUNT(*) AS items_sold FROM order_items i "
                "JOIN products pr ON pr.product_id=i.product_id "
                "JOIN category_translation t "
                "ON t.product_category_name=pr.product_category_name "
                f"GROUP BY category ORDER BY items_sold DESC LIMIT {_top_n(q, 10)}")
    if has("items per order"):
        return ("SELECT ROUND(1.0*COUNT(*)/COUNT(DISTINCT order_id),2) "
                "AS avg_items_per_order FROM order_items")
    if has("freight"):
        return "SELECT ROUND(AVG(freight_value),2) AS avg_freight FROM order_items"

    # --- payments ---
    if has("installments"):
        ptype = "credit_card" if "credit card" in q else None
        where = f" WHERE payment_type='{ptype}'" if ptype else ""
        return ("SELECT ROUND(AVG(payment_installments),2) AS avg_installments "
                f"FROM payments{where}")
    if has("payment type"):
        return ("SELECT payment_type, COUNT(*) AS payments FROM payments "
                "GROUP BY payment_type ORDER BY payments DESC")

    # --- revenue / AOV / time series ---
    quarter = re.search(r"(first|second|third|fourth) quarter of (20\d{2})", q)
    if has("revenue") and quarter:
        qnum = {"first": 1, "second": 2, "third": 3, "fourth": 4}[quarter.group(1)]
        y = int(quarter.group(2))
        start_month = (qnum - 1) * 3 + 1
        end_y, end_m = (y + 1, 1) if qnum == 4 else (y, start_month + 3)
        return ("SELECT ROUND(SUM(p.payment_value),2) AS revenue FROM payments p "
                "JOIN orders o ON o.order_id=p.order_id "
                "WHERE o.order_status='delivered' "
                f"AND o.order_purchase_timestamp >= '{y}-{start_month:02d}-01' "
                f"AND o.order_purchase_timestamp < '{end_y}-{end_m:02d}-01'")
    if has("monthly revenue") or (has("revenue") and has("month")):
        where_year = (f" AND o.order_purchase_timestamp >= '{year}-01-01' "
                      f"AND o.order_purchase_timestamp < '{year + 1}-01-01'") if year else ""
        return ("SELECT strftime('%Y-%m', o.order_purchase_timestamp) AS month, "
                "ROUND(SUM(p.payment_value),2) AS revenue FROM payments p "
                "JOIN orders o ON o.order_id=p.order_id "
                f"WHERE o.order_status='delivered'{where_year} "
                "GROUP BY month ORDER BY month")
    if has("orders per month") or (has("orders") and has("month")):
        where_year = (f" WHERE order_purchase_timestamp >= '{year}-01-01' "
                      f"AND order_purchase_timestamp < '{year + 1}-01-01'") if year else ""
        return ("SELECT strftime('%Y-%m', order_purchase_timestamp) AS month, "
                f"COUNT(*) AS orders FROM orders{where_year} "
                "GROUP BY month ORDER BY month")
    if has("average order value") or has("aov"):
        return ("SELECT ROUND(SUM(p.payment_value)/COUNT(DISTINCT o.order_id),2) "
                "AS aov FROM payments p JOIN orders o ON o.order_id=p.order_id "
                "WHERE o.order_status='delivered'")
    if has("total revenue") or (has("revenue") and has("delivered")):
        return ("SELECT ROUND(SUM(p.payment_value),2) AS revenue FROM payments p "
                "JOIN orders o ON o.order_id=p.order_id "
                "WHERE o.order_status='delivered'")

    # --- order counts ---
    if has("by order status") or has("by status"):
        return ("SELECT order_status, COUNT(*) AS orders FROM orders "
                "GROUP BY order_status ORDER BY orders DESC")
    if has("delivered") and has("how many"):
        return ("SELECT COUNT(*) AS delivered_orders FROM orders "
                "WHERE order_status='delivered'")
    if has("orders") and year:
        return ("SELECT COUNT(*) AS orders FROM orders "
                f"WHERE order_purchase_timestamp >= '{year}-01-01' "
                f"AND order_purchase_timestamp < '{year + 1}-01-01'")
    if has("how many orders") or has("total orders") or has("orders are there"):
        return "SELECT COUNT(*) AS total_orders FROM orders"

    raise UnsupportedQuestion(
        "The offline fallback could not map this question to a known pattern. "
        "Set GEMINI_API_KEY to use the LLM path, or rephrase the question."
    )
