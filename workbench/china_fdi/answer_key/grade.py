"""Grade the worksheet: py grade.py   (add --show to see the key next to wrong answers)"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "_worksheet"))
from grade_core import grade  # noqa: E402

grade(HERE.parent, show_answers="--show" in sys.argv)
