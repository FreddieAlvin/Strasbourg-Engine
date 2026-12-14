"""Choose the final setup S4: S3 plus every technique whose setup S3.x beat S3.

Rule (fixed on 14 Dec 2026, before any result of S3.1-S3.4 was seen):
  a technique is kept when its setup S3.x has a higher mean nDCG@10 than S3 on IN1-IN7, the needs used to choose;
  equal or lower: left out. If no technique is kept, S4 = S3. IN8-IN12 are not looked at here: they confirm S4.
nDCG@10 is used because it counts both the grade (2 above 1) and the rank. Scores are computed as in src/evaluate.py,
with the pool of S3 and S3.1-S3.4 (their top 10), relevant = grade >= 1 for the binary measures.

Output: eval/s4.json (read by src/search.py, which then defines S4), eval/runs/S4.trec (a copy of the already judged
run of the same combination of techniques) and report/tables/s4_choice.tex.

Usage:  python src/select_s4.py                 # stops if a case of the pool has no final grade
        python src/select_s4.py --provisional   # look only: prints the choice, writes nothing
"""
import argparse
import json
from datetime import date
from pathlib import Path

from evaluate import QRELS, RUNS, evaluate, read_qrels, read_run, select_needs

ROOT = Path(__file__).resolve().parents[1]
CHOICE = ROOT / "eval" / "s4.json"
TABLE = ROOT / "report" / "tables" / "s4_choice.tex"
CHOOSE_ON = "IN1-IN7"
BASE = "S3"
TECHNIQUES = {"S3.1": ("reform", "query reformulation"), "S3.2": ("multi", "multi-paragraph scoring"),
              "S3.3": ("hyde", "hypothetical documents (HyDE)"), "S3.4": ("rerank", "cross-encoder re-ranking")}
DEPTH = 10


def s4_run(parts):
    """Name of the existing run that has exactly these techniques (all 16 combinations were run and judged)."""
    order = [p for p, _ in TECHNIQUES.values()]
    parts = tuple(p for p in order if p in parts)
    if not parts:
        return BASE
    if len(parts) == 1:
        return next(s for s, (p, _) in TECHNIQUES.items() if p == parts[0])
    if len(parts) == 4:
        return "S4-all"
    if len(parts) == 3:
        return "S4-no-" + next(p for p in order if p not in parts)
    return "S4-" + "-".join(parts)


def scores(setups, needs, provisional):
    qrels = read_qrels(QRELS)
    runs = {s: {n: r[:DEPTH] for n, r in read_run(RUNS / f"{s}.trec").items()} for s in setups}
    result, missing = {s: {} for s in setups}, 0
    for need in needs:
        pool = set().union(*(runs[s][need] for s in setups))
        judged = {c: g for c, g in qrels.get(need, {}).items() if c in pool}
        missing += len(pool - judged.keys())
        for s in setups:
            result[s][need] = evaluate(runs[s][need], judged, 1)[0]["nDCG@10"] if judged else 0.0
    if missing and not provisional:
        raise SystemExit(f"{missing} cases of the pool have no final grade: finish the judging, run src/qrels.py, "
                         f"or use --provisional to look without writing")
    return result, missing


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--provisional", action="store_true", help="count ungraded cases as not relevant; write nothing")
    args = parser.parse_args()
    needs = select_needs(CHOOSE_ON)
    result, missing = scores([BASE, *TECHNIQUES], needs, args.provisional)
    mean = {s: sum(v.values()) / len(v) for s, v in result.items()}
    kept = [TECHNIQUES[s][0] for s in TECHNIQUES if mean[s] > mean[BASE]]

    print(f"Mean nDCG@10 on {CHOOSE_ON}" + (f"  (PROVISIONAL: {missing} ungraded cases count as not relevant)"
                                           if missing else ""))
    print(f"  {BASE:5} {mean[BASE]:.3f}  base")
    for s, (part, name) in TECHNIQUES.items():
        print(f"  {s:5} {mean[s]:.3f}  {mean[s] - mean[BASE]:+.3f}  {'kept' if part in kept else 'left out'}  ({name})")
    print(f"S4 = S3 + {', '.join(kept) if kept else 'nothing (S4 = S3)'}")
    if args.provisional:
        print("Provisional: nothing written.")
        return

    CHOICE.write_text(json.dumps({
        "techniques": kept, "rule": f"S3.x kept if mean nDCG@10 on {CHOOSE_ON} > S3's", "decided": str(date.today()),
        "mean_ndcg10": {s: round(v, 4) for s, v in mean.items()},
        "per_need": {s: {n: round(x, 4) for n, x in v.items()} for s, v in result.items()}}, indent=2) + "\n")
    rows = [f"{BASE} & base & {mean[BASE]:.3f} & -- & -- \\\\"]
    rows += [f"{s} & {name} & {mean[s]:.3f} & {mean[s] - mean[BASE]:+.3f} & {'kept' if part in kept else 'left out'} \\\\"
             for s, (part, name) in TECHNIQUES.items()]
    TABLE.write_text("\\begin{table}[htbp]\n  \\caption{Choice of the techniques of S4: mean nDCG@10 on IN1--IN7, "
                     "each technique added alone to the hybrid S3.}\n  \\label{tab:s4_choice}\n  \\small\n"
                     "  \\begin{tabular}{llrrl}\n    \\toprule\n    Setup & Technique & nDCG@10 & vs S3 & S4 \\\\\n"
                     "    \\midrule\n    " + "\n    ".join(rows) + "\n    \\bottomrule\n  \\end{tabular}\n\\end{table}\n")
    source = s4_run(kept)
    lines = (RUNS / f"{source}.trec").read_text(encoding="utf-8").splitlines()
    (RUNS / "S4.trec").write_text("".join(" ".join(l.split()[:5] + ["S4"]) + "\n" for l in lines), encoding="utf-8")
    print(f"Wrote {CHOICE.relative_to(ROOT)}, {TABLE.relative_to(ROOT)} and eval/runs/S4.trec (= {source})")


if __name__ == "__main__":
    main()
