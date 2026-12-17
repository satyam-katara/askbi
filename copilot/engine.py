"""Copilot engine: question -> SQL -> validated execution -> result.

Two modes:
- Gemini mode (real LLM): used when GEMINI_API_KEY is set in the
  environment. The prompt contains schema.md + business_notes.md and
  instructs the model to return exactly one SELECT statement.
- Fallback mode (offline demo): deterministic rule-based patterns in
  fallback.py. Clearly labelled in every result; it is not an LLM.

Either way, generated SQL passes validator.validate_select_only before
execution, and the SQLite connection is read-only.
"""
import json
import os
import urllib.request
from pathlib import Path

from . import db, fallback
from .validator import validate_select_only

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Load KEY=value lines from a .env file in the project root into
    os.environ (existing environment variables win). No dependency."""
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


def _read_doc(name: str) -> str:
    path = ROOT / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def build_prompt(question: str) -> str:
    dialect = "T-SQL (SQL Server)" if db.backend() == "sqlserver" else "SQLite"
    return f"""You are a BI copilot that converts business questions into SQL.

Database dialect: {dialect}

Schema:
{_read_doc('schema.md')}

Business definitions (follow these exactly):
{_read_doc('business_notes.md')}

Rules:
- Return exactly ONE read-only SELECT statement and nothing else.
- No markdown fences, no explanation, no semicolon-separated extra statements.
- Never write INSERT, UPDATE, DELETE, DROP, ALTER or any DDL/DML.
- Use the business definitions above (e.g. revenue = delivered orders only).
- Round money and percentages to 2 decimals.

Question: {question}
SQL:"""


def _gemini_sql(question: str) -> str:
    api_key = os.environ["GEMINI_API_KEY"]
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model}:generateContent")
    payload = json.dumps({
        "contents": [{"parts": [{"text": build_prompt(question)}]}],
        "generationConfig": {"temperature": 0},
    }).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"]


def ask(question: str) -> dict:
    """Answer one business question. Returns dict with sql/mode/columns/rows."""
    if os.environ.get("GEMINI_API_KEY"):
        raw_sql, mode = _gemini_sql(question), "gemini"
    else:
        raw_sql, mode = fallback.generate_sql(question), "fallback (offline demo)"
    sql = validate_select_only(raw_sql)
    columns, rows = db.run_query(sql)
    return {"question": question, "mode": mode, "sql": sql,
            "columns": columns, "rows": rows}
