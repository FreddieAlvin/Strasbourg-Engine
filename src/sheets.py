"""Names and reading of the judging sheets, shared by pool.py, judge_sheets.py, overall.py and qrels.py.

    eval/judgments/<need>_<initials>.csv   one sheet per judge and need, e.g. IN1_PP.csv
    eval/judgments/<need>_overall.csv      the collective grade (src/overall.py)
The judges are whoever has sheets: there is no list of names to maintain.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHEETS = ROOT / "eval" / "judgments"
OVERALL = "overall"
SHEET_NAME = re.compile(r"^(IN\d+)_([A-Za-z0-9]+)\.csv$")
COLUMNS = ["case_id", "grade", "assessor", "notes", "hudoc_url", "snippet"]
GRADES = {"0", "1", "2"}
DEPTH = 10                                  # only the top 10 of each run is evaluated
PER_CASE = 3                                # judges per case; an odd number always gives a median grade
EVALUATED = ["S0", "S1", "S2", "S3",        # setups whose top 10 is judged: base setups,
             "S1-reform", "S2-multi", "S2-hyde",                      # techniques on their own base (first design),
             "S3.1", "S3.2", "S3.3", "S3.4",                          # techniques on the hybrid (final design),
             "S4-all", "S4-no-reform", "S4-no-hyde", "S4-no-multi", "S4-no-rerank",   # every combination of
             "S4-reform-multi", "S4-reform-hyde", "S4-reform-rerank",                 # techniques, so that the
             "S4-multi-hyde", "S4-multi-rerank", "S4-hyde-rerank"]                    # chosen S4 is judged
SKIP = "skip"                               # note on rows this judge does not grade: outside those top 10s, or
                                            # assigned to the other judges


def sheet(need, judge):
    return SHEETS / f"{need}_{judge}.csv"


def names():
    """(need, judge) of every sheet, the collective one included."""
    return [m.groups() for m in (SHEET_NAME.match(p.name) for p in sorted(SHEETS.glob("*.csv"))) if m]


def needs():
    return sorted({need for need, _ in names()}, key=lambda n: int(n[2:]))


def judges():
    """Judges in order of initials, PP (the first judge) first."""
    found = {judge for _, judge in names() if judge != OVERALL}
    return sorted(found, key=lambda j: (j != "PP", j))


def read_rows(path):
    """Rows of a sheet; stops if it cannot be read as a judging sheet or a grade is not valid."""
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"{path.name}: column(s) {missing} not found - is it saved as comma-separated CSV?")
        rows = list(reader)
    seen = set()
    for i, row in enumerate(rows, 2):
        for column in ("grade", "assessor", "notes"):
            row[column] = (row[column] or "").strip()
        if row["grade"] and row["grade"] not in GRADES:
            raise SystemExit(f"{path.name} row {i}: grade must be 0, 1 or 2, got {row['grade']!r}")
        if row["case_id"] in seen:
            raise SystemExit(f"{path.name} row {i}: {row['case_id']} appears twice")
        seen.add(row["case_id"])
    return rows


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def is_assigned(row):
    """Whether this judge grades the row (or already did)."""
    return bool(row["grade"]) or row["notes"] != SKIP


def grades(need, judge):
    """case id -> grade (int) for the graded rows of one sheet."""
    return {r["case_id"]: int(r["grade"]) for r in read_rows(sheet(need, judge)) if r["grade"]}
