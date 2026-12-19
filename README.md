# 💬 AskBI: Ask Your Data in Plain English

<p align="center">
  <b>Ask business questions in plain English, get validated read-only SQL and the answer. Gemini LLM + offline fallback, 90% accuracy on 30 evaluation questions.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/SQLite-Read--only-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/SQL%20Server-Optional-CC2927?logo=microsoftsqlserver&logoColor=white" alt="SQL Server">
  <img src="https://img.shields.io/badge/Google-Gemini-8E75B2?logo=googlegemini&logoColor=white" alt="Gemini">
  <img src="https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/Domain-E--commerce-0A66C2" alt="E-commerce">
</p>

---

## 📑 Table of Contents

- [Overview](#-overview)
- [Quick Results](#-quick-results)
- [See It Work](#-see-it-work)
- [Workflow](#-workflow)
- [Business Snapshot](#-business-snapshot)
- [Metric Rules](#-metric-rules)
- [Accuracy Testing](#-accuracy-testing)
- [QA Testing](#-qa-testing)
- [Safety](#️-safety)
- [Dataset](#-dataset)
- [Tools](#️-tools-and-technologies)
- [How to Run](#-how-to-run)
- [Key Files](#️-key-files)
- [Limitations](#️-limitations)

---

## 🔍 Overview

A manager asks, "What was our revenue from delivered orders?" Getting the answer usually means waiting for someone who knows SQL. And two analysts may define "revenue" differently.

AskBI takes the question in plain English, writes the SQL using written business rules, checks it, runs it and shows both the query and the result. The SQL stays visible, so the answer can be checked.

## ⚡ Quick Results

| Measure | Result |
|---|---:|
| Orders in the database | **99,441** |
| Test questions | **30** |
| Gemini mode | **27/30 (90.0%)** |
| Offline fallback | **28/30 (93.3%)*** |
| Written business definitions | **15** |

\* The fallback score shows how many test questions its patterns cover. It is **not** a measure of LLM accuracy.

## 🖥 See It Work

**Gemini mode**

![AskBI in Gemini mode](screenshots/gemini-mode.png)

<details>
<summary><b>Offline fallback mode</b></summary>

![AskBI in offline mode](screenshots/offline-mode.png)

</details>

## 🔄 Workflow

```mermaid
flowchart LR
    A[Question] --> B{API key set?}
    B -- Yes --> C[Gemini + schema.md + business_notes.md]
    B -- No --> D[Rule-based fallback]
    C --> E[SELECT-only validator]
    D --> E
    E --> F[(Database)]
    F --> G[SQL + result table]
```

## 💡 Business Snapshot

| Metric | Value | Why it matters |
|---|---:|---|
| Delivered revenue | R$15,422,461.77 | Main sales figure |
| Average order value | R$159.86 | Typical revenue per delivered order |
| Repeat customers | 2,997 (3.12%) | Very few people ordered more than once, so retention is a clear area to study |
| On-time delivery | 91.89% | About 8 in 100 delivered orders were not on time |
| Average delivery time | 12.56 days | Baseline for delivery improvement |
| Average review score | 4.09 | Overall customer rating |
| Orders from SP | 41,746 | About 42% of all orders come from one state |

## 📏 Metric Rules

The most important of the 15 definitions:

| Term | Rule |
|---|---|
| Revenue | `SUM(payment_value)`, delivered orders only |
| Item revenue | `SUM(price)`, freight kept separate |
| Average order value | Revenue ÷ distinct delivered orders |
| Late order | Delivered after the estimated date |
| Repeat customer | Based on `customer_unique_id`, because `customer_id` changes with every order |
| Category | English name; missing categories left out of rankings |
| Time trends | Grouped by purchase date |

## 🧪 Accuracy Testing

Each of the 30 questions has hand-written expected SQL in `evaluation_questions.json`.

| Mode | Score | Failed |
|---|---:|---|
| Gemini (`gemini-flash-lite-latest`, 17 Dec 2026) | 27/30 | Q11 top categories (English names), Q14 review distribution, Q29 month-over-month growth |
| Offline fallback | 28/30 | Q29, Q30 |

Q30 asks about above-average spenders who gave a 1-star review. Gemini answered it correctly; the fallback could not.

## ✅ QA Testing

15 test cases covering the SQL validator, business rules and edge cases: 14 passed, 1 failed. The failure is a one-cent difference in average order value, documented with its root cause in [test-cases.md](test-cases.md).

## 🛡️ Safety

1. The prompt asks the model for a single `SELECT` statement.
2. `copilot/validator.py` rejects `DELETE`, `UPDATE`, `DROP`, `INSERT`, `ALTER` and multiple statements.
3. SQLite runs the query on a read-only connection.

With SQL Server, use a database login that has read-only access.

## 📦 Dataset

[Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle), September 2016 to October 2018.

| Table | Rows |
|---|---:|
| orders | 99,441 |
| order_items | 112,650 |
| customers | 99,441 (96,096 distinct people) |
| products | 32,951 |
| payments | 103,886 |
| reviews | 99,224 |
| category_translation | 71 |

Geolocation and sellers tables are not loaded.

## 🛠️ Tools and Technologies

| Category | Tools |
|---|---|
| Programming | Python, SQL |
| Database | SQLite; optional SQL Server with `pyodbc` |
| LLM | Google Gemini API |
| Web app | Streamlit |

## 🚀 How to Run

The dataset CSVs are included in `data/`. Build the database, then:

```bash
python build_database.py
python ask.py "What is the total revenue from delivered orders?"
```

The build creates `olist.db` (about 106 MB), which is not stored in the repository. The core uses only the Python standard library.

**Web app**

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

**Docker (no setup needed)**

```bash
docker pull satyamkatara/askbi:latest
docker run -p 8501:8501 satyamkatara/askbi:latest
```

Then open http://localhost:8501. Offline mode works without an API key.

For Gemini mode, pass your key:

```bash
docker run -p 8501:8501 -e GEMINI_API_KEY=your_key satyamkatara/askbi:latest
```

**Gemini mode (optional):** get a free key from [Google AI Studio](https://aistudio.google.com/apikey) and add it to `.env`:

```
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-flash-lite-latest
```

**SQL Server (optional):** set `DB_BACKEND=sqlserver` and install `pyodbc`. The prompt switches to T-SQL.

**Tests**

```bash
python evaluate.py
python tests/test_validator.py
```

## 🗂️ Key Files

| File | Purpose |
|---|---|
| `app.py` / `ask.py` | Web app and command line |
| `build_database.py` | Builds the SQLite database |
| `schema.md`, `business_notes.md` | Context given to the model |
| `copilot/validator.py` | SELECT-only check |
| `evaluate.py`, `evaluation_questions.json` | Accuracy test |
| `tests/test_validator.py` | Validator tests |
| `test-cases.md` | QA test cases and results |

## ⚠️ Limitations

- A query can pass the safety check and still answer the wrong question.
- The validator is keyword-based, not a full SQL parser.
- The fallback handles only familiar, single-intent questions and refuses the rest.
- Data ends in October 2018, so "last quarter" is ambiguous.
- 610 products have no category and are left out of category rankings.
