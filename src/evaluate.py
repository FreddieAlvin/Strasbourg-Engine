"""Score every run against the relevance judgments and draw precision-recall curves.

Input:  eval/qrels.txt          judgments (src/qrels.py)
        eval/runs/<setup>.trec  rankings  (src/run.py)
Output: eval/results/metrics.csv              every metric, per need and setup
        report/tables/eval_summary.tex        mean of each metric per setup
        report/tables/eval_ap.tex             average precision per need and setup
        report/figures/pr_curves.{pdf,png}    11-point interpolated precision-recall curves

Binary metrics (P@k, AP, R-precision, RR, PR curves) count a case as relevant when its grade is at least
--min-grade (default 1: partially relevant counts). nDCG@10 uses the grades directly (gain = grade, as in
lecture 07 slide 58 and trec_eval).
Needs without any relevant case are left out of the means, as in trec_eval.

Pooled evaluation (lecture 07, slide 55: average precision of each system's top-10 list, with the number of
relevant documents known from combining the compared systems):
  - the compared setups (--setups, default S0 S1) define the pool: the cases in their top --depth (default 10);
    only judgments of those cases are used, so cases found only by another setup do not lower their recall;
  - every run is cut at --depth, so every scored case has a judgment; recall is relative to the pool.
The script stops if a case in the pool has no grade.

--needs IN1-IN7 limits the evaluation to some needs (to choose S4 on IN1-IN7 and confirm it on IN8-IN12).
--provisional scores cases without a final grade as not relevant instead of stopping; only for looking at partial
results while judging is still going on (outputs are then labelled provisional).

Usage:  python src/evaluate.py                      # S0 vs S1, top 10
        python src/evaluate.py --setups S1 S2 S3    # lexical, semantic, hybrid (pool of all three)
        python src/evaluate.py --min-grade 2        # strict: only fully relevant cases count
"""
import argparse
import math
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
QRELS = ROOT / "eval" / "qrels.txt"
RUNS = ROOT / "eval" / "runs"
RESULTS = ROOT / "eval" / "results"
TABLES = ROOT / "report" / "tables"
FIGURES = ROOT / "report" / "figures"
RECALL_LEVELS = [i / 10 for i in range(11)]


def read_qrels(path):
    """need -> {case id: grade}"""
    qrels = defaultdict(dict)
    for line in path.read_text(encoding="utf-8").splitlines():
        need, _, case_id, grade = line.split()
        qrels[need][case_id] = int(grade)
    return qrels


def select_needs(spec):
    """'IN1-IN7' or 'IN1,IN3' -> list of need ids."""
    needs = []
    for part in spec.split(","):
        if "-" in part:
            first, last = (int(p.strip()[2:]) for p in part.split("-"))
            needs += [f"IN{i}" for i in range(first, last + 1)]
        else:
            needs.append(part.strip())
    return needs


def read_run(path):
    """need -> case ids in rank order"""
    ranking = defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        need, _, case_id, rank, _, _ = line.split()
        ranking[need].append((int(rank), case_id))
    return {need: [c for _, c in sorted(rows)] for need, rows in ranking.items()}


# ---------------------------------------------------------------- metrics for one ranking

def precision_at(rels, k):
    return sum(rels[:k]) / k


def average_precision(rels, n_relevant):
    """Mean of the precision at each rank where a relevant case appears, over ALL relevant cases."""
    hits, total = 0, 0.0
    for i, rel in enumerate(rels, 1):
        if rel:
            hits += 1
            total += hits / i
    return total / n_relevant


def reciprocal_rank(rels):
    return next((1 / i for i, rel in enumerate(rels, 1) if rel), 0.0)


def ndcg_at(grades, all_grades, k):
    def dcg(gs):
        return sum(g / math.log2(i + 1) for i, g in enumerate(gs[:k], 1))   # gain = grade (lecture 07, slide 58)
    ideal = dcg(sorted(all_grades, reverse=True))
    return dcg(grades) / ideal if ideal else 0.0


def interpolated_pr(rels, n_relevant):
    """11-point interpolated precision: at recall level r, the best precision reached at any recall >= r."""
    points, hits = [], 0
    for i, rel in enumerate(rels, 1):
        hits += rel
        points.append((hits / n_relevant, hits / i))
    return [max((p for r, p in points if r >= level), default=0.0) for level in RECALL_LEVELS]


def evaluate(ranking, judged, min_grade):
    grades = [judged.get(case_id, 0) for case_id in ranking]   # unjudged = not relevant (pooling)
    rels = [g >= min_grade for g in grades]
    n_relevant = sum(g >= min_grade for g in judged.values())
    metrics = {
        "P@5": precision_at(rels, 5),
        "P@10": precision_at(rels, 10),
        "AP": average_precision(rels, n_relevant),
        "R-prec": precision_at(rels, n_relevant),
        "RR": reciprocal_rank(rels),
        "nDCG@10": ndcg_at(grades, list(judged.values()), 10),
        "relevant": n_relevant,
        "retrieved": len(ranking),
    }
    return metrics, interpolated_pr(rels, n_relevant)


# ---------------------------------------------------------------- outputs

def plot_pr(curves, path_stem, depth):
    fig, ax = plt.subplots(figsize=(5, 3.6))
    for setup, values in curves.items():
        ax.plot(RECALL_LEVELS, values, marker="o", markersize=3, label=setup)
    ax.set_xlabel(f"recall (relative to the pool of the top {depth})")
    ax.set_ylabel("interpolated precision")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3)
    ax.legend(title="setup")
    ax.set_title(f"11-point interpolated precision-recall, top {depth} (mean over needs)", fontsize=9)
    fig.tight_layout()
    fig.savefig(f"{path_stem}.pdf")
    fig.savefig(f"{path_stem}.png", dpi=200)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--setups", nargs="+", default=["S0", "S1"],
                        help="setups compared; their top --depth cases form the pool (default: S0 S1)")
    parser.add_argument("--depth", type=int, default=10,
                        help="pool depth and evaluation depth: the rank down to which cases were judged (default 10)")
    parser.add_argument("--needs", help="e.g. IN1-IN7 or IN8,IN9 (default: all needs with judgments)")
    parser.add_argument("--provisional", action="store_true", help="unjudged cases count as not relevant")
    parser.add_argument("--min-grade", type=int, default=1, choices=[1, 2],
                        help="lowest grade that counts as relevant for binary metrics (default 1)")
    args = parser.parse_args()

    if not QRELS.exists() or not QRELS.read_text().strip():
        raise SystemExit("eval/qrels.txt is missing or empty - judge the sheets, then run `python src/qrels.py`")
    qrels = read_qrels(QRELS)
    if args.needs:
        qrels = {n: qrels.get(n, {}) for n in select_needs(args.needs)}
    runs = {s: {need: ranking[:args.depth] for need, ranking in read_run(RUNS / f"{s}.trec").items()}
            for s in args.setups}

    # The pool: judged cases in the top --depth of the compared setups.
    pool = {need: set().union(*(runs[s].get(need, []) for s in args.setups)) for need in qrels}
    unjudged = {need: sorted(pool[need] - qrels[need].keys()) for need in qrels if pool[need] - qrels[need].keys()}
    if unjudged and args.provisional:
        print(f"PROVISIONAL: {sum(map(len, unjudged.values()))} cases in the pool have no final grade and count as "
              f"not relevant")
    elif unjudged:
        raise SystemExit(f"cases in the top {args.depth} of {', '.join(args.setups)} without a grade: {unjudged}")
    pooled = {need: {c: g for c, g in judged.items() if c in pool[need]} for need, judged in qrels.items()}

    rows, curves = [], {}
    for setup, run in runs.items():
        setup_curves = []
        for need, judged in sorted(pooled.items()):
            if not any(g >= args.min_grade for g in judged.values()):
                print(f"warning: {need} has no case with grade >= {args.min_grade}; left out of the means")
                continue
            metrics, curve = evaluate(run.get(need, []), judged, args.min_grade)
            rows.append({"setup": setup, "need": need, **metrics})
            setup_curves.append(curve)
        curves[setup] = [sum(c[i] for c in setup_curves) / len(setup_curves) for i in range(len(RECALL_LEVELS))]

    table = pd.DataFrame(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    table.to_csv(RESULTS / "metrics.csv", index=False, float_format="%.4f")

    # R-precision stays in metrics.csv but is not summarised: with runs cut at --depth it is capped whenever a
    # need has more relevant cases in the pool than the depth.
    measures = ["P@5", "P@10", "AP", "RR", "nDCG@10"]
    summary = table.groupby("setup")[measures].mean().rename(columns={"AP": f"MAP@{args.depth}", "RR": "MRR"})
    per_need = table.pivot(index="need", columns="setup", values="AP")
    p10 = table.pivot(index="need", columns="setup", values="P@10")
    judged_n = sum(len(p) for p in pooled.values())
    print(f"\nPool: top {args.depth} of {' + '.join(args.setups)} = {judged_n} judged cases; runs cut at rank "
          f"{args.depth}; relevant = grade >= {args.min_grade}; means over {table['need'].nunique()} needs\n")
    print(summary.round(3).to_string())
    print(f"\nAverage precision at {args.depth} per need\n")
    print(per_need.round(3).to_string())
    print("\n11-point interpolated precision (mean over needs)")
    print(pd.DataFrame(curves, index=[f"{r:.1f}" for r in RECALL_LEVELS]).T.round(3).to_string())

    TABLES.mkdir(parents=True, exist_ok=True)
    caption = "partially relevant counts as relevant" if args.min_grade == 1 else "only fully relevant counts"
    pool_note = f"pool and runs: top {args.depth} of {', '.join(args.setups)}"
    summary.to_latex(TABLES / "eval_summary.tex", float_format="%.3f", label="tab:eval_summary", position="htbp",
                     caption=f"Mean effectiveness per retrieval setup over the information needs ({pool_note}; "
                             f"{caption}; MAP relative to the pool).")
    per_need.to_latex(TABLES / "eval_ap.tex", float_format="%.3f", label="tab:eval_ap", position="htbp",
                      caption=f"Average precision at {args.depth} per information need and retrieval setup "
                              f"({pool_note}).")
    p10.loc["mean"] = p10.mean()
    p10.to_latex(TABLES / "eval_p10.tex", float_format="%.2f", label="tab:eval_p10", position="htbp",
                 caption="Precision at 10 per information need and retrieval setup.")
    FIGURES.mkdir(parents=True, exist_ok=True)
    plot_pr(curves, FIGURES / "pr_curves", args.depth)
    print("\nWrote eval/results/metrics.csv, report/tables/eval_summary.tex, report/tables/eval_ap.tex, "
          "report/tables/eval_p10.tex, report/figures/pr_curves.{pdf,png}")


if __name__ == "__main__":
    main()
