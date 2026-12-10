"""Make the judging sheets, add a judge, or change a judge's initials.

All judges have the same cases. `rebuild` makes the sheets anew for the current setups and assigns three judges to
every case; the cases a judge already graded stay theirs. It refuses when a judge other than the first one has grades.
The first judge's sheets keep their rows and their order, and new cases are appended. In the other sheets the rows to
grade come first, in a random order of their own for each judge, so that nothing shows which setup found a case or
when it was pooled; the rows marked "skip" are at the end.

Usage:  python src/judge_sheets.py rebuild
        python src/judge_sheets.py add AF           # a new judge, with every row "skip"; then rebuild
        python src/judge_sheets.py rename J3 RS     # IN*_J3.csv -> IN*_RS.csv
"""
import argparse
import random
import re

import pool
from sheets import DEPTH, OVERALL, SKIP, is_assigned, judges, needs, read_rows, sheet, write_rows


def add(judge):
    source = judges()[0]
    for need in needs():
        path = sheet(need, judge)
        if path.exists():
            print(f"{path.name} already exists, left unchanged")
            continue
        write_rows(path, [{**r, "grade": "", "assessor": "", "notes": SKIP} for r in read_rows(sheet(need, source))])
        print(path.name)


def rebuild():
    people = judges()
    first = people[0]
    for need in needs():
        for judge in people[1:]:
            if any(r["grade"] for r in read_rows(sheet(need, judge))):
                raise SystemExit(f"{need}_{judge}.csv already has grades; nothing was changed")

    all_needs, top = pool.load_needs(), pool.read_runs(DEPTH)
    master, assigned = {}, {}
    for need_id, need in all_needs.items():
        rows = read_rows(sheet(need_id, first))
        missing = sorted(top[need_id] - {r["case_id"] for r in rows})
        new = list(pool.describe(missing, need["query"]).values()) if missing else []
        random.Random(f"{need_id}-{first}").shuffle(new)
        master[need_id] = rows + new
        for row in rows:
            if row["grade"] and row["case_id"] in top[need_id]:
                assigned[need_id, row["case_id"]] = {first}
    pool.assign({n: top[n] for n in all_needs}, assigned, people)

    for need_id, rows in master.items():
        for judge in people:
            own = [dict(r) if judge == first else {**r, "grade": "", "assessor": "", "notes": ""} for r in rows]
            own = [pool.mark(r, judge, (need_id, r["case_id"]), top, assigned) for r in own]
            if judge != first:
                random.Random(f"{need_id}-{judge}").shuffle(own)
                own.sort(key=lambda r: r["notes"] == SKIP)   # stable: keeps the random order inside each group
            write_rows(sheet(need_id, judge), own)
            todo = sum(is_assigned(r) and not r["grade"] for r in own)
            print(f"{need_id}_{judge}: {len(own):3} rows, {sum(bool(r['grade']) for r in own):2} graded, {todo} to grade")


def rename(old, new):
    targets = [sheet(need, new) for need in needs()]
    if any(p.exists() for p in targets):
        raise SystemExit(f"there are already sheets for {new}")
    for need in needs():
        if not sheet(need, old).exists():
            continue
        rows = read_rows(sheet(need, old))
        if any(r["assessor"] == old for r in rows):
            write_rows(sheet(need, old), [{**r, "assessor": new if r["assessor"] == old else r["assessor"]}
                                          for r in rows])
        sheet(need, old).rename(sheet(need, new))
        print(f"{need}_{old}.csv -> {need}_{new}.csv")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["rebuild", "add", "rename"])
    parser.add_argument("initials", nargs="*", help="add: the new judges; rename: old and new initials")
    args = parser.parse_args()
    for name in args.initials:
        if not re.fullmatch(r"[A-Za-z0-9]+", name) or name.lower() == OVERALL:
            parser.error(f"not usable as initials: {name}")
    if args.action == "rebuild" and not args.initials:
        rebuild()
    elif args.action == "add" and args.initials:
        for judge in args.initials:
            add(judge)
    elif args.action == "rename" and len(args.initials) == 2 and args.initials[0] in judges():
        rename(*args.initials)
    else:
        parser.error(f"see the usage at the top of src/judge_sheets.py; judges: {', '.join(judges())}")


if __name__ == "__main__":
    main()
