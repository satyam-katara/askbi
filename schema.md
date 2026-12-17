# Database schema — Olist e-commerce (SQLite: `olist.db`)

Real Olist Brazilian E-Commerce data, loaded from the CSVs in `data/` by
`build_database.py`. Purchase timestamps span 2016-09-04 to 2018-10-17
(2016 and late-2018 months are sparse; most volume is 2017–2018).
All timestamps are ISO text (`YYYY-MM-DD HH:MM:SS`). Money is in BRL (R$).

## orders — 99,441 rows. One row per order.
| Column | Type | Meaning | Sample |
|---|---|---|---|
| order_id | TEXT PK | Unique order id | `e481f51cbdc54678b7cc49136f2d6af7` |
| customer_id | TEXT FK → customers.customer_id | Customer record for this order (new id per order) | `9ef432eb6251297304e76186b10a928d` |
| order_status | TEXT | delivered / shipped / canceled / unavailable / invoiced / processing / created / approved | `delivered` |
| order_purchase_timestamp | TEXT | When the order was placed | `2017-10-02 10:56:33` |
| order_approved_at | TEXT | Payment approval time (may be NULL) | `2017-10-02 11:07:15` |
| order_delivered_carrier_date | TEXT | Handed to carrier (may be NULL) | `2017-10-04 19:55:00` |
| order_delivered_customer_date | TEXT | Delivered to customer (NULL if not delivered; 8 delivered orders also lack it) | `2017-10-10 21:25:13` |
| order_estimated_delivery_date | TEXT | Promised delivery date | `2017-10-18 00:00:00` |

## order_items — 112,650 rows. One row per item in an order.
| Column | Type | Meaning | Sample |
|---|---|---|---|
| order_id | TEXT FK → orders.order_id | Parent order | `00010242fe8c5a6d1ba2dd792cb16214` |
| order_item_id | INTEGER | Item sequence within the order | `1` |
| product_id | TEXT FK → products.product_id | Product sold | `4244733e06e7ecb4970a6e2683c13e61` |
| seller_id | TEXT | Seller id (sellers table not loaded) | `48436dade18ac8b2bce089ec2a041202` |
| shipping_limit_date | TEXT | Seller shipping deadline | `2017-09-19 09:45:35` |
| price | REAL | Item price in R$ (excludes freight) | `58.9` |
| freight_value | REAL | Freight charged for this item in R$ | `13.29` |

## customers — 99,441 rows. One row per order's customer record.
| Column | Type | Meaning | Sample |
|---|---|---|---|
| customer_id | TEXT PK | Per-order customer id (join key from orders) | `06b8999e2fba1a1fbc88172c00ba8bc7` |
| customer_unique_id | TEXT | Stable person id across orders — use this for repeat-customer logic (96,096 distinct people) | `861eff4711a542e4b93843c6dd7febb0` |
| customer_zip_code_prefix | TEXT | ZIP prefix | `14409` |
| customer_city | TEXT | City (lowercase, Portuguese) | `franca` |
| customer_state | TEXT | Brazilian state code | `SP` |

## products — 32,951 rows. One row per product.
| Column | Type | Meaning | Sample |
|---|---|---|---|
| product_id | TEXT PK | Unique product id | `1e9e8ef04dbcff4541ed26657ea517e5` |
| product_category_name | TEXT | Category in Portuguese (610 products have NULL) | `perfumaria` |
| product_name_lenght | INTEGER | Name length (spelling as in source data) | `40` |
| product_description_lenght | INTEGER | Description length | `287` |
| product_photos_qty | INTEGER | Number of photos | `1` |
| product_weight_g | REAL | Weight in grams | `225` |
| product_length_cm / product_height_cm / product_width_cm | REAL | Dimensions in cm | `16 / 10 / 14` |

## payments — 103,886 rows. One row per payment instrument used on an order (an order can have several).
| Column | Type | Meaning | Sample |
|---|---|---|---|
| order_id | TEXT FK → orders.order_id | Parent order | `b81ef226f3fe1789b1e8b2acac839d17` |
| payment_sequential | INTEGER | Payment sequence within the order | `1` |
| payment_type | TEXT | credit_card / boleto / voucher / debit_card / not_defined | `credit_card` |
| payment_installments | INTEGER | Number of installments | `8` |
| payment_value | REAL | Amount paid with this instrument, R$ | `99.33` |

## reviews — 99,224 rows. Customer reviews (not every order has one; some orders have more than one row).
| Column | Type | Meaning | Sample |
|---|---|---|---|
| review_id | TEXT | Review id | `7bc2406110b926393aa56f80a40eba40` |
| order_id | TEXT FK → orders.order_id | Reviewed order | `73fc7af87114b39712e6da79b0a377eb` |
| review_score | INTEGER | 1 (worst) to 5 (best) | `4` |
| review_comment_title | TEXT | Optional title (often NULL) | — |
| review_comment_message | TEXT | Optional comment (often NULL) | — |
| review_creation_date | TEXT | Review date | `2018-01-18 00:00:00` |
| review_answer_timestamp | TEXT | When the review was answered | `2018-01-18 21:46:59` |

## category_translation — 71 rows. Portuguese → English category names.
| Column | Type | Meaning | Sample |
|---|---|---|---|
| product_category_name | TEXT PK | Portuguese category | `beleza_saude` |
| product_category_name_english | TEXT | English category | `health_beauty` |

## Join paths
- orders → customers on `customer_id`; person-level analysis groups by `customer_unique_id`.
- orders → order_items → products → category_translation.
- orders → payments (sum `payment_value` per order before averaging).
- orders → reviews on `order_id`.
