"""SELECT-only SQL validation.

Every query the copilot generates (LLM or fallback) must pass this check
before it is executed. The database connection is also opened read-only
(SQLite) as a second line of defence.
"""
import re

FORBIDDEN = {
    "DELETE", "UPDATE", "DROP", "INSERT", "ALTER", "CREATE", "TRUNCATE",
    "REPLACE", "PRAGMA", "ATTACH", "DETACH", "VACUUM", "GRANT", "REVOKE",
    "EXEC", "EXECUTE", "CALL", "MERGE", "INTO",
}


class UnsafeSQLError(ValueError):
    pass


def _strip_string_literals(sql: str) -> str:
    # Remove '...' literals so keywords inside strings don't false-positive.
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def validate_select_only(sql: str) -> str:
    """Return the cleaned SQL if it is a single read-only SELECT, else raise."""
    if sql is None or not str(sql).strip():
        raise UnsafeSQLError("Empty SQL.")
    cleaned = str(sql).strip()
    # Strip markdown code fences if the model added them.
    cleaned = re.sub(r"^```(?:sql)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    # One optional trailing semicolon; any other semicolon = multi-statement.
    body = cleaned[:-1].strip() if cleaned.endswith(";") else cleaned
    if ";" in _strip_string_literals(body):
        raise UnsafeSQLError("Multiple statements are not allowed.")
    scrubbed = _strip_string_literals(body)
    first = re.match(r"^\s*([A-Za-z]+)", scrubbed)
    if not first or first.group(1).upper() not in {"SELECT", "WITH"}:
        raise UnsafeSQLError("Only SELECT queries are allowed.")
    words = {w.upper() for w in re.findall(r"[A-Za-z_]+", scrubbed)}
    bad = sorted(words & FORBIDDEN)
    if bad:
        raise UnsafeSQLError(f"Forbidden keyword(s) in query: {', '.join(bad)}")
    return body
