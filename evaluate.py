"""Run the 30-question evaluation and write evaluation_results.csv.

Usage: python evaluate.py
Each question has hand-written expected SQL (evaluation_questions.json).
The copilot's answer is compared with the expected result as a multiset of
rows with floats rounded to 2 decimals. Failures are recorded honestly
with a reason; nothing is hidden or re-run until it passes.
"""
import csv
import json
from collections import Counter
from pathlib import Path

from copilot import db
from copilot.engine import ask
from copilot.fallback import UnsupportedQuestion
from copilot.validator import UnsafeSQLError, validate_select_only

ROOT = Path(__file__).resolve().parent


def normalize(rows):
    def norm_value(v):
        return round(v, 2) if isinstance(v, float) else v
    return Counter(tuple(norm_value(v) for v in row) for row in rows)


def preview(rows, limit=3):
    text = "; ".join(str(r) for r in rows[:limit])
    return text + (" ..." if len(rows) > limit else "")


def main():
    questions = json.loads((ROOT / "evaluation_questions.json").read_text())
    results = []
    for item in questions:
        expected_sql = validate_select_only(item["expected_sql"])
        _, expected_rows = db.run_query(expected_sql)
        row = {"id": item["id"], "question": item["question"],
               "difficulty": item["difficulty"], "mode": "", "generated_sql": "",
               "expected": preview(expected_rows), "got": "",
               "result": "FAIL", "failure_reason": ""}
        try:
            answer = ask(item["question"])
            row["mode"] = answer["mode"]
            row["generated_sql"] = answer["sql"]
            row["got"] = preview(answer["rows"])
            if normalize(answer["rows"]) == normalize(expected_rows):
                row["result"] = "PASS"
            else:
                row["failure_reason"] = (
                    f"Result mismatch: expected {len(expected_rows)} row(s), "
                    f"got {len(answer['rows'])} row(s) with different values.")
        except UnsupportedQuestion as exc:
            row["mode"] = "fallback (offline demo)"
            row["failure_reason"] = f"Unsupported offline: {exc}"
        except UnsafeSQLError as exc:
            row["failure_reason"] = f"Generated SQL rejected by validator: {exc}"
        except Exception as exc:  # recorded, not swallowed silently
            row["failure_reason"] = f"{type(exc).__name__}: {exc}"
        results.append(row)
        print(f"[{row['result']}] Q{item['id']}: {item['question']}")

    passed = sum(r["result"] == "PASS" for r in results)
    total = len(results)
    with open(ROOT / "evaluation_results.csv", "w", newline="",
              encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    print(f"\nAccuracy: {passed}/{total} = {100.0 * passed / total:.1f}%")
    print(f"Wrote {ROOT / 'evaluation_results.csv'}")


if __name__ == "__main__":
    main()
