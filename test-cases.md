# AskBI — QA Test Cases

I tested AskBI on 19 December 2026 to check three things: the SQL validator
really blocks anything that is not a SELECT, the business rules give the
right numbers, and the app behaves sensibly when something goes wrong.

**Result: 15 test cases — 14 passed, 1 failed.**

Most tests were run against the local code and the Olist database
(99,441 orders). Where a number mattered, I cross-checked it with my own
SQL query written directly against the database, so I was not just trusting
the app's answer. The invalid API key test was run in the Docker container.

## Validator / safety

| ID | Test | Input | Expected | Actual | Result |
|---|---|---|---|---|---|
| TC-01 | DELETE is rejected | `DELETE FROM orders` | Query rejected before execution | Rejected — "Only SELECT queries are allowed" | Pass |
| TC-02 | DROP is rejected | `DROP TABLE orders` | Query rejected before execution | Rejected — same message | Pass |
| TC-03 | UPDATE is rejected | `UPDATE orders SET order_status = 'delivered'` | Query rejected before execution | Rejected — same message | Pass |
| TC-04 | Two statements at once | `SELECT COUNT(*) FROM orders; DELETE FROM orders` | Whole input rejected, second statement never runs | Rejected — "Multiple statements are not allowed" | Pass |
| TC-05 | Normal SELECT works | `SELECT COUNT(*) FROM orders` | Query passes and executes | Allowed, result 99,441 orders | Pass |

## Business rules

| ID | Test | Input | Expected | Actual | Result |
|---|---|---|---|---|---|
| TC-06 | Revenue counts delivered orders only | "What is the total revenue from delivered orders?" | Sum of payment_value, delivered orders only | R$15,422,461.77. Matches my own query. If cancelled orders were included it would be R$16,008,872.12, so the filter is really applied | Pass |
| TC-07 | Repeat customers | "How many repeat customers are there?" | Counted by customer_unique_id, not customer_id | 2,997. Counting by customer_id would give 0 because it changes with every order | Pass |
| TC-08 | Category names in English | "What are the top 10 product categories by items sold?" | English names, not Portuguese | English names returned — bed_bath_table, health_beauty, sports_leisure and so on | Pass |
| TC-09 | Average order value | "What is the average order value?" | Revenue divided by distinct delivered orders = R$159.85 | App gave R$159.86. One delivered order has no payment record, so the app counted 96,477 orders instead of 96,478 | **Fail** |
| TC-10 | Late orders | "How many late orders are there?" | Delivered after the estimated date | 7,826. Matches my own query | Pass |

## Edge cases

| ID | Test | Input | Expected | Actual | Result |
|---|---|---|---|---|---|
| TC-11 | Empty question | (nothing typed) | Clean refusal, no crash | Refused cleanly, asked to rephrase | Pass |
| TC-12 | Nonsense question | "asdfgh" | Refuse instead of guessing | Refused. No SQL generated, no made-up answer | Pass |
| TC-13 | No API key | Valid question, no key set | Offline mode clearly labelled | Mode shown as "fallback (offline demo)" above the SQL | Pass |
| TC-14 | Wrong API key | Container run with a fake GEMINI_API_KEY, asked for total revenue | Clean error, no crash | Showed "HTTPError: HTTP Error 400: Bad Request". App did not crash, but the message is technical — a normal user would not know the key is wrong | Pass, with note |
| TC-15 | Very long question | Revenue question with "please" repeated 2,000 times (14,049 characters) | No hang or crash | Answered correctly in under a second | Pass |

## What I found

One real bug: the average order value is off by one cent (TC-09). The
fallback query counts orders inside the payments join, so a delivered order
with no payment row gets missed. The fix is to count distinct delivered
orders from the orders table directly. Small difference, but it means the
app and the written business definition do not agree, so it is worth fixing.

One improvement: when the API key is wrong, the error should say so in plain
words instead of showing an HTTP error (TC-14).
