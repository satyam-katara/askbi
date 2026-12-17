# Business definitions

One definition per line. The copilot prompt includes this file verbatim, and
the offline fallback follows the same definitions.

1. Revenue = SUM(payments.payment_value) for orders with order_status = 'delivered' only.
2. Item revenue = SUM(order_items.price); it excludes freight and is not the same as revenue.
3. Average order value (AOV) = revenue / COUNT(DISTINCT delivered order_id).
4. An order is late when order_delivered_customer_date > order_estimated_delivery_date.
5. On-time % = delivered orders with a delivery date that are not late / all delivered orders with a delivery date × 100.
6. Delivery time in days = order_delivered_customer_date − order_purchase_timestamp, averaged over delivered orders with a delivery date.
7. A repeat customer is a customer_unique_id with more than one order (never count customer_id, which changes per order).
8. Repeat customer % = repeat customers / COUNT(DISTINCT customer_unique_id) × 100.
9. Cancellation rate % = orders with order_status = 'canceled' / all orders × 100.
10. Items sold = COUNT(*) of order_items rows; items per order = items sold / COUNT(DISTINCT order_id) in order_items.
11. Category reporting uses product_category_name_english via category_translation; products with NULL category are excluded from category rankings.
12. Review metrics use reviews.review_score (1–5); 5-star % = reviews with score 5 / all reviews × 100.
13. Monthly/quarterly figures bucket by order_purchase_timestamp, not delivery date.
14. Money and percentages are rounded to 2 decimals; currency is Brazilian real (R$).
15. "Top N" means ORDER BY the stated metric DESC LIMIT N; ties are not broken further.
