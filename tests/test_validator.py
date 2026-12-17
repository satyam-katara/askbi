"""Validator tests. Run: python -m pytest tests/  (or plain python)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from copilot.validator import UnsafeSQLError, validate_select_only


def test_accepts_select():
    assert validate_select_only("SELECT COUNT(*) FROM orders;")


def test_accepts_with():
    assert validate_select_only("WITH m AS (SELECT 1 AS x) SELECT * FROM m")


def test_rejects_delete():
    try:
        validate_select_only("DELETE FROM orders WHERE order_id='x'")
    except UnsafeSQLError:
        return
    raise AssertionError("DELETE was not rejected")


def test_rejects_multi_statement():
    try:
        validate_select_only("SELECT 1; DROP TABLE orders")
    except UnsafeSQLError:
        return
    raise AssertionError("Multi-statement was not rejected")


def test_rejects_update_inside_with():
    try:
        validate_select_only("WITH m AS (SELECT 1) UPDATE orders SET order_status='x'")
    except UnsafeSQLError:
        return
    raise AssertionError("UPDATE was not rejected")


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
