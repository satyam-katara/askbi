"""Ask the copilot one question from the command line.

Usage:
    python ask.py "What are the top 5 customer states by number of orders?"
"""
import sys

from copilot.engine import ask
from copilot.fallback import UnsupportedQuestion


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)
    question = " ".join(sys.argv[1:])
    try:
        answer = ask(question)
    except UnsupportedQuestion as exc:
        print(f"Cannot answer offline: {exc}")
        raise SystemExit(2)
    print(f"Mode: {answer['mode']}")
    print(f"SQL:  {answer['sql']}\n")
    print(" | ".join(answer["columns"]))
    for row in answer["rows"][:20]:
        print(" | ".join(str(v) for v in row))
    if len(answer["rows"]) > 20:
        print(f"... ({len(answer['rows'])} rows total)")


if __name__ == "__main__":
    main()
