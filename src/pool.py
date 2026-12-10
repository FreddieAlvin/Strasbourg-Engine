"""Build the judging pool: the union of the top-k cases of every run, one sheet per information need and judge.

Output: eval/judgments/<need id>_<initials>.csv with the columns
    case_id, grade, assessor, notes, hudoc_url, snippet
`grade` (0, 1, 2 - see eval/needs.json) and `assessor` are filled in by hand; see eval/JUDGING.md.

Pooling (slide 37): only the top-k results of the compared setups are judged; unjudged cases count as
not relevant. Rows carry no setup or rank, so the judge cannot tell which setup retrieved a case.
Every case in the top 10 of an evaluated setup (EVALUATED in src/sheets.py) is assigned to three judges; the rows a
judge does not grade are marked "skip". Re-running keeps every row and every grade, appends the new cases of new
setups and assigns them. src/judge_sheets.py adds judges and makes the first version of the sheets.

Usage:  python src/pool.py              # top 10 of every evaluated setup
        python src/pool.py --depth 20   # also list deeper cases (not assigned, marked "skip")
"""
import argparse
import json
import random
import re
from collections import defaultdict

import requests

from sheets import (DEPTH, EVALUATED, PER_CASE, ROOT, SHEETS, SKIP, is_assigned, judges, read_rows, sheet,
                    write_rows)

NEEDS = ROOT / "eval" / "needs.json"
RUNS = ROOT / "eval" / "runs"
SOLR = "http://localhost:8983/solr/cases/select"
HUDOC = "https://hudoc.echr.coe.int/eng?i={}"


def read_runs(depth):
    """need id -> set of case ids ranked in the top `depth` of any evaluated setup."""
    pool = defaultdict(set)
    for path in (RUNS / f"{setup}.trec" for setup in EVALUATED):
        for line in path.read_text(encoding="utf-8").splitlines():
            need, _, case_id, rank, _, _ = line.split()
            if int(rank) <= depth:
                pool[need].add(case_id)
    return pool


def describe(case_ids, query):
    """HUDOC link and a query-highlighted snippet for each case (one Solr request)."""
    params = {
        "q": query, "defType": "edismax", "qf": "facts", "q.op": "OR",
        "fq": "{!terms f=id}" + ",".join(case_ids), "rows": len(case_ids),
        "fl": "id",
        "hl": "true", "hl.fl": "facts", "hl.snippets": 2, "hl.fragsize": 300,
        "hl.tag.pre": "[", "hl.tag.post": "]",
    }
    result = requests.get(SOLR, params=params).json()
    snippets = result.get("highlighting", {})
    rows = {}
    for doc in result["response"]["docs"]:
        text = " ... ".join(s for s in snippets.get(doc["id"], {}).get("facts", []) if s)
        rows[doc["id"]] = {
            "case_id": doc["id"], "grade": "", "assessor": "", "notes": "",
            "hudoc_url": HUDOC.format(doc["id"]),
            "snippet": re.sub(r"\s+", " ", text),
        }
    return rows


def load_needs():
    with open(NEEDS, encoding="utf-8") as f:
        return {n["id"]: n for n in json.load(f)["needs"]}


def assign(top, assigned, people):
    """Add judges to `assigned` ({(need, case): set of judges}) until every case of `top` has PER_CASE of them.

    The judge with fewest cases so far is taken first, then the one with fewest cases in that need, then at random
    (fixed seed). Cases that already have judges go first, so that the others can balance them out."""
    total = {j: sum(j in a for a in assigned.values()) for j in people}
    in_need = {(n, j): sum(j in a for (m, _), a in assigned.items() if m == n) for n in top for j in people}
    draw = random.Random("assignment")
    cases = [(n, c) for n in sorted(top) for c in sorted(top[n])]
    draw.shuffle(cases)
    cases.sort(key=lambda case: -len(assigned.get(case, ())))
    for need, case_id in cases:
        chosen = assigned.setdefault((need, case_id), set())
        while len(chosen) < min(PER_CASE, len(people)):
            judge = min((j for j in people if j not in chosen),
                        key=lambda j: (total[j], in_need[need, j], draw.random()))
            chosen.add(judge)
            total[judge] += 1
            in_need[need, judge] += 1


def mark(row, judge, case, top, assigned):
    """Set or clear "skip" on an ungraded row; the judge's own notes are never touched."""
    if not row["grade"] and row["notes"] in ("", SKIP):
        row["notes"] = "" if case[1] in top[case[0]] and judge in assigned.get(case, ()) else SKIP
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--depth", type=int, default=DEPTH, help=f"top-k of each setup to pool (default {DEPTH})")
    args = parser.parse_args()
    needs, pool, top = load_needs(), read_runs(args.depth), read_runs(DEPTH)
    people = judges() or ["J1"]
    SHEETS.mkdir(parents=True, exist_ok=True)

    sheets = {(n, j): read_rows(sheet(n, j)) for n in needs for j in people}
    assigned = {}
    for (need, judge), rows in sheets.items():
        for row in rows:
            if row["case_id"] in top[need] and is_assigned(row):
                assigned.setdefault((need, row["case_id"]), set()).add(judge)
    assign({n: top[n] for n in needs}, assigned, people)

    for need_id, need in needs.items():
        known = {j: {row["case_id"] for row in sheets[need_id, j]} for j in people}
        wanted = pool[need_id].union(*known.values())
        new_ids = sorted(c for c in wanted if any(c not in k for k in known.values()))
        new_rows = list(describe(new_ids, need["query"]).values()) if new_ids else []
        random.Random(f"{need_id}-{len(new_ids)}").shuffle(new_rows)  # blind and reproducible order
        for judge in people:
            rows = sheets[need_id, judge] + [dict(r) for r in new_rows if r["case_id"] not in known[judge]]
            rows = [mark(r, judge, (need_id, r["case_id"]), top, assigned) for r in rows]
            write_rows(sheet(need_id, judge), rows)
            todo = sum(is_assigned(r) and not r["grade"] for r in rows)
            print(f"{need_id}_{judge}: {len(rows):3} rows, {sum(bool(r['grade']) for r in rows)} graded, {todo} to grade")


if __name__ == "__main__":
    main()
