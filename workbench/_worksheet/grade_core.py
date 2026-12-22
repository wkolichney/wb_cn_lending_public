"""Shared grader for workbench/<source>/answer_key/grade.py.

Compares <source>/draft/my_answers.csv (columns: question_id, answer)
against <source>/answer_key/answers.json (written by make_key.py).

Lenient on purpose:
  number -> 156 == "156.0" == " 156 "; float answers pass within the key's tolerance
  text   -> case and surrounding spaces ignored ("Yes" == "yes ")
  list   -> order, case, spaces and separators (, ; |) ignored
  short  -> not auto-graded; prints the model answer so you can self-check
"""
import csv
import json
import math
import re
import sys
from pathlib import Path


def _num(x):
    try:
        return float(str(x).replace(",", "").strip())
    except ValueError:
        return None


def _items(x):
    if isinstance(x, list):
        parts = x
    else:
        parts = re.split(r"[,;|\n]+", str(x))
    return {str(p).strip().casefold() for p in parts if str(p).strip()}


def _is_right(q, given):
    kind = q["type"]
    if kind == "number":
        g, a = _num(given), _num(q["answer"])
        if g is None or a is None:
            return False
        return math.isclose(g, a, rel_tol=q.get("rel_tol", 1e-9), abs_tol=q.get("tol", 1e-9))
    if kind == "text":
        ok = q["answer"] if isinstance(q["answer"], list) else [q["answer"]]
        return str(given).strip().casefold() in {str(o).strip().casefold() for o in ok}
    if kind == "list":
        return _items(given) == _items(q["answer"])
    raise ValueError(f"unknown question type {kind}")


def grade(source_dir, show_answers=False):
    source_dir = Path(source_dir)
    key_path = source_dir / "answer_key" / "answers.json"
    mine_path = source_dir / "draft" / "my_answers.csv"
    if not key_path.exists():
        sys.exit(f"no key yet: run  py {source_dir / 'answer_key' / 'make_key.py'}")
    if not mine_path.exists():
        sys.exit(f"no answers yet: run the last cell of the worksheet to write {mine_path}")

    key = json.loads(key_path.read_text(encoding="utf-8"))
    with open(mine_path, newline="", encoding="utf-8") as fh:
        mine = {r["question_id"].strip(): r["answer"] for r in csv.DictReader(fh)}

    right = graded = 0
    print(f"\n{key['source']}  (key made {key['made_at']} from {key['raw_file']})\n")
    for qid, q in key["questions"].items():
        given = mine.get(qid)
        blank = given is None or str(given).strip() in ("", "None", "nan")
        if q["type"] == "short":
            print(f"  {qid}  SELF-CHECK\n        you:   {'(blank)' if blank else given}\n        model: {q['model']}")
            continue
        graded += 1
        if blank:
            mark = "BLANK"
        elif _is_right(q, given):
            mark, right = "RIGHT", right + 1
        else:
            mark = "WRONG"
        extra = f"   (you: {given!s}; key: {q['answer']})" if mark == "WRONG" and show_answers else ""
        print(f"  {qid}  {mark}{extra}")

    extra_ids = sorted(set(mine) - set(key["questions"]))
    if extra_ids:
        print(f"\n  ids in your csv that the key doesn't have: {extra_ids}")
    print(f"\n{right}/{graded} auto-graded right. "
          f"{'' if show_answers else 'Add --show to see the key next to wrong answers.'}")


if __name__ == "__main__":
    grade(sys.argv[1], show_answers="--show" in sys.argv)
