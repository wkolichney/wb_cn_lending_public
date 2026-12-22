"""Instant feedback inside a worksheet.

    from checks import Checks
    ck = Checks(SOURCE_DIR)        # reads <source>/answer_key/checkpoints.json
    ck("borrower_rows", len(v))    # OK, or MISS + expected value + hint
    ck.progress()                  # how many checkpoints you've hit

checkpoints.json is written by <source>/answer_key/make_key.py, from the raw file,
with code separate from pipeline/.
"""
import json
import math
from pathlib import Path


class Checks:
    def __init__(self, source_dir):
        path = Path(source_dir) / "answer_key" / "checkpoints.json"
        if not path.exists():
            raise SystemExit(f"no checkpoints yet: run  py {Path(source_dir) / 'answer_key' / 'make_key.py'}")
        self.cp = json.loads(path.read_text(encoding="utf-8"))["checkpoints"]
        self.passed = set()

    def __call__(self, name, got):
        c = self.cp[name]
        want, tol = c["value"], c.get("tol", 1e-9)
        try:
            ok = math.isclose(float(got), float(want), abs_tol=tol)
        except (TypeError, ValueError):
            ok = str(got).strip().casefold() == str(want).strip().casefold()
        if ok:
            self.passed.add(name)
            print(f"  OK    {name} = {got}")
        else:
            print(f"  MISS  {name}: you {got}, expected {want}")
            if c.get("hint"):
                print(f"        hint: {c['hint']}")
        return ok

    def expect(self, name):
        """The target, for when you want to aim at it before writing the step."""
        return self.cp[name]["value"]

    def progress(self):
        left = [n for n in self.cp if n not in self.passed]
        print(f"{len(self.passed)}/{len(self.cp)} checkpoints hit"
              + (f"; not yet: {', '.join(left)}" if left else ""))
