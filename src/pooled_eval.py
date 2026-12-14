"""Pooled MAP and 11-point precision-recall curves for the setups compared on the slides, with trec_eval.

The relevant set of each need is the pool of the compared setups only: the judged cases that appear in the
top 10 of at least one of them (lecture 07, slide 55: "relevant documents known, combining both systems").
eval/qrels.txt also holds cases that only other setups put in its top 10; they are left out here, so they do not lower
the recall of S0 and S1. Every case in the top 10 of the compared setups is judged, so P@10 and nDCG@10 are
exact; MAP, recall and the curves are relative to the pool (true recall is unknown).
The runs are cut at the same depth as the pool (each system's top-10 list, as on slide 55): below rank 10 a
case only has a grade if another setup put it in its top 10, which would credit one setup's lower ranks unevenly.
With the cut, MAP and the curves equal those of src/evaluate.py (this script is their trec_eval cross-check).

Relevant = grade >= 1 (partially relevant counts). nDCG@10 uses gain = grade (trec_eval, lecture 07 slide 58).

Input:  eval/qrels.txt, eval/runs/<setup>.trec
Output: eval/results/pooled_<setups>.csv           MAP, P@10, nDCG@10, MRR, pooled R@10 per need and setup
        report/tables/eval_pooled.tex              the same, mean per setup
        report/figures/pr_curves_<setups>.{pdf,png}  mean 11-point interpolated precision-recall curves

Usage:  python src/pooled_eval.py            # S0 vs S1
        python src/pooled_eval.py S1 S2 S3
"""
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pytrec_eval

ROOT = Path(__file__).resolve().parents[1]
DEPTH = 10            # judging depth of the pool
REL_LEVEL = 1         # lowest grade that counts as relevant
RECALL = [i / 10 for i in range(11)]
MEASURES = {"map", "P_10", "ndcg_cut_10", "recip_rank", "recall_10", "iprec_at_recall"}
SHOW = {"map": "MAP", "P_10": "P@10", "ndcg_cut_10": "nDCG@10", "recip_rank": "MRR", "recall_10": "R@10"}
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#14213d", "#8f6bd6"]   # same order as src/plot_p10.py
INK, MUTED, GRID = "#2b2b29", "#6b6b66", "#e4e4e0"


def read_qrels(path):
    qrels = defaultdict(dict)
    for line in path.read_text(encoding="utf-8").splitlines():
        need, _, case_id, grade = line.split()
        qrels[need][case_id] = int(grade)
    return qrels


def read_run(path):
    """need -> {case id: score} for the top DEPTH ranks, plus need -> case ids in rank order"""
    scores, ranked = defaultdict(dict), defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        need, _, case_id, rank, score, _ = line.split()
        if int(rank) <= DEPTH:   # each system's top-DEPTH list, the depth that was judged
            scores[need][case_id] = float(score)
        ranked[need].append((int(rank), case_id))
    return scores, {n: [c for _, c in sorted(rows)] for n, rows in ranked.items()}


def main():
    setups = sys.argv[1:] or ["S0", "S1"]
    qrels = read_qrels(ROOT / "eval" / "qrels.txt")
    runs = {s: read_run(ROOT / "eval" / "runs" / f"{s}.trec") for s in setups}

    pool = {need: set().union(*(runs[s][1].get(need, [])[:DEPTH] for s in setups)) for need in qrels}
    unjudged = {n: pool[n] - set(qrels[n]) for n in qrels if pool[n] - set(qrels[n])}
    if unjudged:
        raise SystemExit(f"cases in the top {DEPTH} without a grade: {unjudged}")
    pooled = {need: {c: g for c, g in judged.items() if c in pool[need]} for need, judged in qrels.items()}
    dropped = sum(len(qrels[n]) - len(pooled[n]) for n in qrels)

    rows, curves = [], {}
    evaluator = pytrec_eval.RelevanceEvaluator(pooled, MEASURES, relevance_level=REL_LEVEL)
    for setup in setups:
        result = evaluator.evaluate(runs[setup][0])
        for need, m in sorted(result.items()):
            relevant = sum(g >= REL_LEVEL for g in pooled[need].values())
            rows.append({"setup": setup, "need": need, "relevant_in_pool": relevant,
                         **{label: m[key] for key, label in SHOW.items()}})
        curves[setup] = [sum(m[f"iprec_at_recall_{r:.2f}"] for m in result.values()) / len(result) for r in RECALL]

    table = pd.DataFrame(rows)
    tag = "_".join(s.lower() for s in setups)
    out_csv = ROOT / "eval" / "results" / f"pooled_{tag}.csv"
    table.to_csv(out_csv, index=False, float_format="%.4f")
    summary = table.groupby("setup")[list(SHOW.values())].mean()
    summary.to_latex(ROOT / "report" / "tables" / "eval_pooled.tex", float_format="%.2f", label="tab:eval_pooled",
                     position="htbp",
                     caption=f"Mean effectiveness of {', '.join(setups)} over the information needs, with the "
                             f"pool of their top {DEPTH} (partially relevant counts as relevant; MAP and R@10 are "
                             f"relative to the pool).")
    plot(curves, ROOT / "report" / "figures" / f"pr_curves_{tag}", table["need"].nunique())

    print(f"Pool: top {DEPTH} of {' + '.join(setups)}, {sum(len(p) for p in pooled.values())} judged cases "
          f"({dropped} cases found only by other setups left out). Relevant = grade >= {REL_LEVEL}.\n")
    print(table.pivot(index="need", columns="setup", values="MAP").round(2).to_string(), "\n")
    print(summary.round(2).to_string(), "\n")
    print("11-point interpolated precision (mean over needs)")
    print(pd.DataFrame(curves, index=[f"{r:.1f}" for r in RECALL]).T.round(2).to_string())
    print(f"\nWrote {out_csv.relative_to(ROOT)}, report/tables/eval_pooled.tex, "
          f"report/figures/pr_curves_{tag}.pdf/.png")


def plot(curves, path_stem, n_needs):
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    for i, (setup, values) in enumerate(curves.items()):
        ax.plot(RECALL, values, color=COLORS[i % len(COLORS)], linewidth=2, marker="o", markersize=5,
                markeredgecolor="white", markeredgewidth=1.2, label=setup)
    ax.set_xlabel(f"recall (relative to the pool of the top {DEPTH})", color=MUTED)
    ax.set_ylabel("interpolated precision", color=MUTED)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(0, 1.05)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.set_title(f"11-point interpolated precision-recall, mean over {n_needs} needs", color=INK, fontsize=10, loc="left")
    ax.legend(frameon=False, loc="lower left", labelcolor=INK)
    fig.tight_layout()
    fig.savefig(f"{path_stem}.pdf")
    fig.savefig(f"{path_stem}.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
