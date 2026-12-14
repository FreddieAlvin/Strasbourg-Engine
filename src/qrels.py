"""Convert the judging sheets into a TREC qrels file and report the agreement between judges.

Input:  eval/judgments/<need>_overall.csv     collective grades, used for the qrels; updated first (src/overall.py)
        eval/judgments/<need>_<initials>.csv  each judge's grades, used for the agreement
Output: eval/qrels.txt                        one line per graded case:  <need id> 0 <case id> <grade>
        eval/results/assessments.csv          every judge's grade and the collective grade, per case

Rows without a grade are left out of qrels.txt; src/evaluate.py stops if one of them is in the evaluated top 10.

Usage:  python src/qrels.py               # collective grades
        python src/qrels.py --judge PP    # the grades of one judge only
"""
import argparse
import csv
from collections import Counter
from itertools import combinations

import overall
from sheets import OVERALL, PER_CASE, ROOT, grades, judges, needs, read_rows, sheet

QRELS = ROOT / "eval" / "qrels.txt"
ASSESSMENTS = ROOT / "eval" / "results" / "assessments.csv"
AI_DRAFT = "[AI draft]"


def fleiss_kappa(cases):
    """Agreement beyond chance; cases = one list of labels per case, all by the same number of judges.
    With two judges this is Scott's pi. None when every label is the same (undefined)."""
    n = len(cases[0])
    counts = [Counter(labels) for labels in cases]
    observed = sum((sum(c * c for c in k.values()) - n) / (n * (n - 1)) for k in counts) / len(cases)
    total = Counter(label for labels in cases for label in labels)
    expected = sum((c / (n * len(cases))) ** 2 for c in total.values())
    return (observed - expected) / (1 - expected) if expected < 1 else None


def cohen_kappa(pairs):
    """Agreement of two judges beyond chance; None when undefined."""
    n = len(pairs)
    observed = sum(x == y for x, y in pairs) / n
    a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    expected = sum(a[label] * b[label] for label in a) / n ** 2
    return (observed - expected) / (1 - expected) if expected < 1 else None


def line(name, cases, kappa):
    same = sum(len(set(c)) == 1 for c in cases) / len(cases)
    binary = [[g >= 1 for g in c] for c in cases]
    same_binary = sum(len(set(c)) == 1 for c in binary) / len(cases)
    value = kappa(binary)
    print(f"  {name:9} {len(cases):3} cases   same grade {same:4.0%}   same relevant/not {same_binary:4.0%}   "
          f"kappa {'undefined' if value is None else f'{value:.2f}'}")


def check_assessors(people):
    for need in needs():
        for judge in people:
            graded = [r for r in read_rows(sheet(need, judge)) if r["grade"]]
            blank = sum(not r["assessor"] for r in graded)
            other = sorted({r["assessor"] for r in graded if r["assessor"] and r["assessor"].upper() != judge.upper()})
            if blank:
                print(f"warning: {need}_{judge}.csv: {blank} graded row(s) without assessor")
            if other:
                print(f"warning: {need}_{judge}.csv: assessor {', '.join(other)} in {judge}'s sheet")


def main():
    people = judges()
    parser = argparse.ArgumentParser()
    parser.add_argument("--judge", choices=people, help="use one judge's grades instead of the collective ones")
    args = parser.parse_args()
    source = args.judge or OVERALL
    if source == OVERALL:
        overall.main()   # the collective grades always reflect the current sheets
        print()
    missing = [n for n in needs() if not sheet(n, source).exists()]
    if missing:
        raise SystemExit(f"no {source} sheet for {', '.join(missing)}")
    check_assessors(people)

    lines, table, per_need = [], [], {}
    for need in needs():
        final = grades(need, source)
        by = {j: grades(need, j) for j in people}
        lines += [f"{need} 0 {c} {g}" for c, g in sorted(final.items())]
        print(f"{need}: {len(final):3} graded, {sum(g >= 1 for g in final.values())} relevant (grade 1 or 2)")
        for c in sorted(set(final).union(*by.values())):
            table.append({"need": need, "case_id": c, **{j: by[j].get(c, "") for j in people},
                          source if source == OVERALL else "used": final.get(c, "")})
        per_need[need] = by
    QRELS.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    print(f"Wrote {len(lines)} judgments ({source}) -> eval/qrels.txt")
    ASSESSMENTS.parent.mkdir(parents=True, exist_ok=True)
    with open(ASSESSMENTS, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["need", "case_id", *people, OVERALL if source == OVERALL else "used"])
        writer.writeheader()
        writer.writerows(table)

    active = [j for j in people if any(per_need[n][j] for n in per_need)]
    if len(active) < 2:
        return
    # Cases graded on a teammate's behalf (note "[AI draft] ...") carry the same judgment more than once,
    # so they are kept in the qrels but left out of the agreement.
    drafted = {(n, r["case_id"]) for n in per_need for j in people
               for r in read_rows(sheet(n, j)) if r["notes"].startswith(AI_DRAFT)}
    for need, by in per_need.items():
        for j in by:
            by[j] = {c: g for c, g in by[j].items() if (need, c) not in drafted}
    print(f"\nAgreement on the individual sheets, kappa on relevant/not ({', '.join(active)}); "
          f"per need: cases with {PER_CASE} grades; {len(drafted)} AI-drafted cases left out")
    pooled = []
    for need, by in per_need.items():
        given = {c: [by[j][c] for j in active if c in by[j]] for c in sorted(set().union(*by.values()))}
        cases = [labels for labels in given.values() if len(labels) == PER_CASE]   # Fleiss: same number of judges
        if cases:
            line(need, cases, fleiss_kappa)
        pooled += cases
    if pooled:
        line("all", pooled, fleiss_kappa)
    for a, b in combinations(active, 2):
        cases = [[by[a][c], by[b][c]] for by in per_need.values() for c in sorted(by[a].keys() & by[b].keys())]
        if cases:
            line(f"{a}-{b}", cases, cohen_kappa)


if __name__ == "__main__":
    main()
