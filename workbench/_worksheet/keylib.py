"""Small helpers shared by every answer_key/make_key.py.

The keys are computed straight from the raw file with plain pandas, written
separately from pipeline/ code, so a bug in the pipeline doesn't also end up
in the key.
"""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MANUAL = ROOT / "dataset" / "import" / "manual"
API_CACHE = ROOT / "dataset" / "import" / "api" / "_cache"

# World Bank regions that sit in country_alternate.csv with an iso3-looking code.
REGION_CODES = ["AFE", "AFR", "AFW", "CSS", "EAS", "LCN", "MEA", "PSS", "SAS", "WLD"]


def country_alt():
    return pd.read_csv(MANUAL / "country_alternate.csv", keep_default_na=False, na_values=[""])


def country_set():
    """iso3 codes of real countries in the country list (regions removed)."""
    return set(country_alt()["iso3"].dropna()) - set(REGION_CODES)


def need(path):
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"raw file missing: {path}\n"
                         "API sources: run the pipeline once (it saves the snapshot). "
                         "Manual sources: see the source's note.md for the download link.")
    return path


def num(q_answer, tol=1e-9):
    return {"type": "number", "answer": float(q_answer), "tol": tol}


def text(answer):
    return {"type": "text", "answer": answer}


def lst(items):
    return {"type": "list", "answer": sorted(str(i) for i in items)}


def short(model):
    return {"type": "short", "model": model}


def cp(value, hint="", tol=1e-9):
    """A worksheet checkpoint: the value a step should produce, and what to look at if it doesn't."""
    return {"value": value, "tol": tol, "hint": hint}


def write_checkpoints(here, source, checkpoints):
    out = Path(here).resolve().parent / "checkpoints.json"
    payload = {"source": source,
               "made_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
               "checkpoints": checkpoints}
    out.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    print(f"wrote {out} ({len(checkpoints)} checkpoints)")


def write_key(here, source, raw_file, questions):
    out = Path(here).resolve().parent / "answers.json"
    payload = {"source": source,
               "made_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
               "raw_file": str(raw_file),
               "questions": questions}
    out.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    print(f"wrote {out} ({len(questions)} questions)")
