"""Database access layer.

Default backend is SQLite (portable, zero setup). To point the copilot at
SQL Server instead, set:

    DB_BACKEND=sqlserver
    SQLSERVER_CONNECTION_STRING="DRIVER={ODBC Driver 18 for SQL Server};SERVER=...;DATABASE=olist;Trusted_Connection=yes;"

and `pip install pyodbc`. Note: the offline fallback engine emits SQLite
dialect SQL; with SQL Server, use Gemini mode (the prompt tells the model
which dialect to write).
"""
import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = ROOT / "olist.db"
MAX_ROWS = 1000


def backend() -> str:
    return os.environ.get("DB_BACKEND", "sqlite").strip().lower()


def connect():
    if backend() == "sqlserver":
        import pyodbc  # optional dependency, only needed for SQL Server

        conn_str = os.environ.get("SQLSERVER_CONNECTION_STRING", "")
        if not conn_str:
            raise RuntimeError(
                "DB_BACKEND=sqlserver but SQLSERVER_CONNECTION_STRING is not set."
            )
        return pyodbc.connect(conn_str)
    db_path = Path(os.environ.get("OLIST_DB_PATH", DEFAULT_DB_PATH))
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found at {db_path}. Run: python build_database.py"
        )
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def run_query(sql: str):
    """Execute a (already validated) SELECT and return (columns, rows)."""
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute(sql)
        columns = [d[0] for d in cur.description] if cur.description else []
        rows = [tuple(r) for r in cur.fetchmany(MAX_ROWS)]
        return columns, rows
    finally:
        conn.close()
