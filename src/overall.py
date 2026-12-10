"""Collective grade of all judges: eval/judgments/<need>_overall.csv, same format as the judges' sheets.

For each case the grades of its judges (three per case) are combined with the median:
  - median is a grade                              -> that grade, assessor "overall"
  - median falls between two grades (e.g. 1 1 2 2) -> grade blank, note "DISCUSS": the group agrees on a grade, types
                                                      it here and writes "group" as assessor
  - same, but some judges have not graded it yet   -> grade blank, note "WAITING"
The notes show every judge's grade, so judges should not open these files before they finish their own sheets.
Re-running updates the computed grades and never changes a grade decided by the group.

Usage:  python src/overall.py
"""
from collections import Counter
from statistics import median_high, median_low

from sheets import OVERALL, SKIP, grades, is_assigned, judges, needs, read_rows, sheet, write_rows


def combine(values):
    """The median grade, or None when it falls between two grades."""
    low, high = median_low(values), median_high(values)
    return low if low == high else None


def main():
    people = judges()
    print(f"Judges: {', '.join(people)}")
    for need in needs():
        given = {j: grades(need, j) for j in people}
        expected = Counter(r["case_id"] for j in people for r in read_rows(sheet(need, j)) if is_assigned(r))
        decided = {r["case_id"]: r for r in read_rows(sheet(need, OVERALL))
                   if r["grade"] and r["assessor"] != OVERALL}
        rows, seen, count = [], set(), Counter()
        for judge in people:
            for row in read_rows(sheet(need, judge)):
                case_id = row["case_id"]
                if case_id in seen:
                    continue
                seen.add(case_id)
                by = {j: g[case_id] for j, g in given.items() if case_id in g}
                detail = " ".join(f"{j}={g}" for j, g in by.items()) + f" ({len(by)} of {expected[case_id]} judges)"
                if case_id in decided:
                    new = {k: decided[case_id][k] for k in ("grade", "assessor", "notes")}
                    new["assessor"] = new["assessor"] or "group"
                    count["group"] += 1
                elif not by:
                    new = {"grade": "", "assessor": "", "notes": "" if expected[case_id] else SKIP}
                elif (final := combine(list(by.values()))) is not None:
                    new = {"grade": str(final), "assessor": OVERALL, "notes": detail}
                    count["complete" if len(by) == expected[case_id] else "incomplete"] += 1
                else:
                    status = "DISCUSS" if len(by) == expected[case_id] else "WAITING"
                    new = {"grade": "", "assessor": "", "notes": f"{status}: {detail}"}
                    count[status] += 1
                rows.append({**row, **new})
        write_rows(sheet(need, OVERALL), rows)
        print(f"{need}: " + (", ".join(f"{n} {k}" for k, n in count.items()) or "nothing graded"))


if __name__ == "__main__":
    main()
