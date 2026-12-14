"""Collect everything the interface shows into one file: app/results.json.

For every final setup (S0-S4) and need: the top 10 with title, year, states, articles, snippet, every judge's grade
and note, and the collective grade; P@5, P@10, AP, RR and nDCG@10 per need and as means over IN1-IN7 (choose),
IN8-IN12 (confirm) and all needs; 11-point P-R curves; agreement between judges; the S4 choice; judging progress.
Scores are computed as in src/evaluate.py, with the pool of the top 10 of the final setups.

Final mode also writes the report's results: report/tables/final_results.tex, report/tables/final_per_need.tex and
report/figures/pr_final.{pdf,png} (provisional mode never touches the report).

Usage:  python src/export_results.py                # stops if a case of the pool has no final grade
        python src/export_results.py --provisional  # ungraded cases count as not relevant; marked in the file
"""
import argparse
import json
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path

import sheets
from evaluate import QRELS, RECALL_LEVELS, RUNS, evaluate, read_qrels, read_run, select_needs
from qrels import AI_DRAFT, cohen_kappa, fleiss_kappa
from select_s4 import BASE, CHOICE, TECHNIQUES, s4_run

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "app" / "results.json"
CASES = ROOT / "data" / "processed" / "cases.jsonl"
DEPTH = 10
GROUPS = {"choose": "IN1-IN7", "confirm": "IN8-IN12", "all": "IN1-IN12"}
SETUPS = [
    ("S0", "Baseline", "lexical", "BM25 on lowercased words (checkpoint baseline)"),
    ("S1", "Lexical", "lexical", "BM25 with English analysis: stopwords, stemming, accent folding"),
    ("S2", "Semantic", "semantic", "bge-small-en-v1.5 vector per paragraph; a case scores as its nearest paragraph"),
    ("S3", "Hybrid", "hybrid", "Reciprocal Rank Fusion of S1 and S2"),
    ("S3.1", "Hybrid + query reformulation", "technique", "8 LLM-written alternative terms added to the lexical side"),
    ("S3.2", "Hybrid + multi-paragraph", "technique", "semantic side scores a case by its 3 nearest paragraphs"),
    ("S3.3", "Hybrid + HyDE", "technique", "semantic side searches with the query plus 3 LLM-written invented facts"),
    ("S3.4", "Hybrid + cross-encoder", "technique", "top 100 re-ordered by a cross-encoder reading query and paragraph"),
]
def s4_choice(provisional):
    if CHOICE.exists():
        return json.loads(CHOICE.read_text(encoding="utf-8")), False
    if not provisional:
        raise SystemExit("eval/s4.json is missing: run src/select_s4.py first")
    from select_s4 import scores                                    # provisional: the same rule, nothing written
    result, _ = scores([BASE, *TECHNIQUES], select_needs(GROUPS["choose"]), True)
    mean = {s: sum(v.values()) / len(v) for s, v in result.items()}
    return {"techniques": [TECHNIQUES[s][0] for s in TECHNIQUES if mean[s] > mean[BASE]],
            "rule": "S3.x kept if mean nDCG@10 on IN1-IN7 > S3's", "mean_ndcg10": mean}, True


def pretty_title(title):
    """'CASE OF REFAH PARTISI (THE WELFARE PARTY) AND OTHERS v. TURKEY' -> 'Refah Partisi (The Welfare Party) and Others v. Turkey'."""
    words = title.removeprefix("CASE OF ").title().split()
    small = {"And", "Of", "The", "V.", "In", "On", "For", "De", "Du", "La", "Le", "Von", "Van", "Der"}
    return " ".join(w.lower() if i and w in small else w for i, w in enumerate(words)).replace(" (no. ", " (No. ")


def case_info(ids):
    info = {}
    with open(CASES, encoding="utf-8") as f:
        for line in f:
            cid = line.split('"id": "', 1)[1].split('"', 1)[0]   # "id" is the first key of every line
            if cid in ids:
                c = json.loads(line)
                info[cid] = {"title": pretty_title(c["title"]),
                             "year": c["year"], "states": c["defendants"], "articles": c["alleged_articles"],
                             "outcome": c["outcome"]}
    return info


def ablate(kept, qrels, needs):
    """S4 against S4 without each technique it keeps (every combination was run and judged)."""
    if not kept:
        return []
    variants = {"S4": s4_run(kept), **{f"without {t}": s4_run([k for k in kept if k != t]) for t in kept}}
    runs = {v: {n: r[:DEPTH] for n, r in read_run(RUNS / f"{run}.trec").items()} for v, run in variants.items()}
    out = []
    for v, run in variants.items():
        row = {"variant": v, "run": run}
        for g, spec in GROUPS.items():
            vals = []
            for n in select_needs(spec):
                pool = set().union(*(runs[x][n] for x in runs))
                judged = {c: q for c, q in qrels.get(n, {}).items() if c in pool}
                vals.append(evaluate(runs[v][n], judged, 1)[0] if judged else {"P@10": 0.0, "nDCG@10": 0.0})
            row[g] = {k: round(sum(x[k] for x in vals) / len(vals), 4) for k in ("P@10", "nDCG@10")}
        out.append(row)
    return out


def write_report(setups, means, metrics, pr, rn, ablation):
    import matplotlib.pyplot as plt
    tables, figures = ROOT / "report" / "tables", ROOT / "report" / "figures"
    ids = [s["id"] for s in setups]
    best = {(g, k): max(means[g][i][k] for i in ids) for g in ("choose", "confirm") for k in ("P@10", "AP", "nDCG@10")}
    cell = lambda g, i, k: (f"\\textbf{{{means[g][i][k]:.3f}}}" if means[g][i][k] == best[g, k] else f"{means[g][i][k]:.3f}")
    rows = [f"{s['id']} & {s['name']} & " + " & ".join(cell(g, s["id"], k) for g in ("choose", "confirm")
                                                        for k in ("P@10", "AP", "nDCG@10")) + " \\\\" for s in setups]
    (tables / "final_results.tex").write_text(
        "\\begin{table*}[t]\n  \\caption{Mean effectiveness of the setups (top 10; pool: top 10 of all setups shown; three "
        "assessors per case, median grade; best value in bold). IN1--IN7 chose S4; IN8--IN12 confirm it.}\n"
        "  \\label{tab:final_results}\n  \\small\n  \\begin{tabular}{llrrrrrr}\n    \\toprule\n"
        "    & & \\multicolumn{3}{c}{IN1--IN7 (choose)} & \\multicolumn{3}{c}{IN8--IN12 (confirm)} \\\\\n"
        "    Setup & & P@10 & MAP@10 & nDCG@10 & P@10 & MAP@10 & nDCG@10 \\\\\n    \\midrule\n    "
        + "\n    ".join(rows) + "\n    \\bottomrule\n  \\end{tabular}\n\\end{table*}\n", encoding="utf-8")
    needs = list(metrics[ids[0]])
    show = ["S1", "S2", "S3", "S4"]
    lines = [f"{n} & " + " & ".join(f"{metrics[i][n]['nDCG@10']:.2f}" for i in show) + " \\\\" for n in needs]
    (tables / "final_per_need.tex").write_text(
        "\\begin{table}[htbp]\n  \\caption{nDCG@10 per information need.}\n  \\label{tab:final_per_need}\n  \\small\n"
        "  \\begin{tabular}{lrrrr}\n    \\toprule\n    Need & " + " & ".join(show) + " \\\\\n    \\midrule\n    "
        + "\n    ".join(lines) + "\n    \\bottomrule\n  \\end{tabular}\n\\end{table}\n", encoding="utf-8")
    colors = {"S1": "#2a78d6", "S2": "#1baf7a", "S3": "#e07b39", "S4": "#14213d"}
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True)
    for ax, g, label in zip(axes, ("choose", "confirm"), ("IN1-IN7 (choose)", "IN8-IN12 (confirm)")):
        for i in show:
            ax.plot(RECALL_LEVELS, pr[g][i], marker="o", markersize=3, color=colors[i], label=i)
        ax.set_title(label, fontsize=9)
        ax.set_xlabel("recall (relative to the pool)")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("interpolated precision")
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(figures / "pr_final.pdf")
    fig.savefig(figures / "pr_final.png", dpi=200)
    plt.close(fig)
    order = [s["id"] for s in setups]
    body = [f"{n} & " + " & ".join(f"\\texttt{{{rn[s][n]}}}" for s in ("S1", "S2", "S3", "S4")) + " \\\\" for n in rn[order[0]]]
    (tables / "final_rn.tex").write_text(
        "\\begin{table}[htbp]\n  \\caption{Individual relevance assessments of the top 10 (R: relevant, grade 1 or 2; "
        "N: not relevant), rank 1 to 10. All setups: interface and \\texttt{app/results.json}.}\n  \\label{tab:final_rn}\n"
        "  \\small\n  \\begin{tabular}{lllll}\n    \\toprule\n    Need & S1 & S2 & S3 & S4 \\\\\n    \\midrule\n    "
        + "\n    ".join(body) + "\n    \\bottomrule\n  \\end{tabular}\n\\end{table}\n", encoding="utf-8")
    # The two per-need tables in one (report, page limit): R/N sequence and nDCG@10 of each setup.
    body = [f"{n} & " + " & ".join(f"\\texttt{{{rn[s][n]}}} & {metrics[s][n]['nDCG@10']:.2f}" for s in show) + " \\\\"
            for n in rn[order[0]]]
    (tables / "final_needs.tex").write_text(
        "\\begin{table*}[t]\n  \\caption{Per need: relevance of the top 10, rank 1 to 10 (R: grade 1 or 2; N: grade 0), "
        "and nDCG@10. IN1--IN7 chose S4; IN8--IN12 confirm it. All setups: interface and \\texttt{app/results.json}.}\n"
        "  \\label{tab:final_needs}\n  \\small\n  \\begin{tabular}{l" + "lr" * len(show) + "}\n    \\toprule\n    Need & "
        + " & ".join(f"\\multicolumn{{2}}{{c}}{{{s} {next(x['name'] for x in setups if x['id'] == s)}}}" for s in show)
        + " \\\\\n    \\midrule\n    " + "\n    ".join(body[:7]) + "\n    \\midrule\n    " + "\n    ".join(body[7:])
        + "\n    \\bottomrule\n  \\end{tabular}\n\\end{table*}\n", encoding="utf-8")
    if ablation:
        lines = [f"{a['variant']} & " + " & ".join(f"{a[g][k]:.3f}" for g in ("choose", "confirm") for k in ("P@10", "nDCG@10"))
                 + " \\\\" for a in ablation]
        (tables / "final_ablation.tex").write_text(
            "\\begin{table}[htbp]\n  \\caption{Ablation of S4: each technique it keeps removed in turn (pool: top 10 of the setups in this table).}\n"
            "  \\label{tab:final_ablation}\n  \\small\n  \\begin{tabular}{lrrrr}\n    \\toprule\n"
            "    & \\multicolumn{2}{c}{IN1--IN7} & \\multicolumn{2}{c}{IN8--IN12} \\\\\n"
            "    Setup & P@10 & nDCG@10 & P@10 & nDCG@10 \\\\\n    \\midrule\n    " + "\n    ".join(lines)
            + "\n    \\bottomrule\n  \\end{tabular}\n\\end{table}\n", encoding="utf-8")
    print("Wrote report/tables/final_results.tex, final_per_need.tex, final_rn.tex" + (", final_ablation.tex" if ablation else "")
          + " and report/figures/pr_final.{pdf,png}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--provisional", action="store_true")
    args = parser.parse_args()
    choice, choice_provisional = s4_choice(args.provisional)
    setups = [dict(zip(("id", "name", "type", "description"), s)) for s in SETUPS]
    run_of = {s["id"]: s["id"] for s in setups}
    s4 = s4_run(choice["techniques"])
    run_of["S4"] = s4
    setups.append({"id": "S4", "name": "Final", "type": "final",
                   "description": "S3 + " + (", ".join(choice["techniques"]) or "nothing") + " (techniques that beat S3)",
                   "run": s4})

    needs = json.loads((ROOT / "eval" / "needs.json").read_text(encoding="utf-8"))["needs"]
    qrels = read_qrels(QRELS)
    runs = {s: {n: r[:DEPTH] for n, r in read_run(RUNS / f"{run}.trec").items()} for s, run in run_of.items()}
    people = sheets.judges()
    rows = {n["id"]: {} for n in needs}
    for need in rows:
        for judge in [*people, sheets.OVERALL]:
            for r in sheets.read_rows(sheets.sheet(need, judge)):
                entry = rows[need].setdefault(r["case_id"], {"snippet": r["snippet"], "url": r["hudoc_url"], "judges": {}})
                if judge == sheets.OVERALL:
                    entry["overall"] = int(r["grade"]) if r["grade"] else None
                    entry["status"] = r["notes"] if not r["grade"] else r["assessor"]
                elif r["grade"]:
                    entry["judges"][judge] = {"grade": int(r["grade"]), "note": r["notes"]}
    pool = {n: set().union(*(runs[s][n] for s in runs)) for n in rows}
    info = case_info(set().union(*pool.values()))

    missing = {n: sorted(c for c in pool[n] if c not in qrels.get(n, {})) for n in rows}
    if any(missing.values()) and not args.provisional:
        raise SystemExit(f"{sum(map(len, missing.values()))} cases of the pool have no final grade; use --provisional")

    metrics, curves = {s: {} for s in runs}, {s: {} for s in runs}
    for need in rows:
        judged = {c: g for c, g in qrels.get(need, {}).items() if c in pool[need]}
        for s in runs:
            m, curve = evaluate(runs[s][need], judged, 1) if judged else ({}, [0.0] * len(RECALL_LEVELS))
            metrics[s][need] = {k: round(v, 4) for k, v in m.items() if k in ("P@5", "P@10", "AP", "RR", "nDCG@10")}
            curves[s][need] = [round(x, 4) for x in curve]
    means = {g: {s: {k: round(sum(metrics[s][n][k] for n in select_needs(spec)) / len(select_needs(spec)), 4)
                     for k in ("P@5", "P@10", "AP", "RR", "nDCG@10")} for s in runs} for g, spec in GROUPS.items()}
    pr = {g: {s: [round(sum(curves[s][n][i] for n in select_needs(spec)) / len(select_needs(spec)), 4)
                  for i in range(len(RECALL_LEVELS))] for s in runs} for g, spec in GROUPS.items()}

    results = {n: {s: [{"rank": i, "case_id": c, **info.get(c, {}), **rows[n].get(c, {"judges": {}})}
                       for i, c in enumerate(runs[s][n], 1)] for s in runs} for n in rows}
    # Individual relevance assessments: R (grade 1 or 2) / N (grade 0) / ? (no final grade yet), rank 1 to 10.
    rn = {s: {n: "".join("?" if qrels.get(n, {}).get(c) is None else "R" if qrels[n][c] >= 1 else "N"
                         for c in runs[s][n]) for n in rows} for s in runs}
    ablation = ablate(choice["techniques"], qrels, list(rows))

    graded = {j: sum(len(sheets.grades(n, j)) for n in rows) for j in people}
    pool_all = {n: {c for j in people for r in sheets.read_rows(sheets.sheet(n, j)) if sheets.is_assigned(r)
                    for c in [r["case_id"]]} for n in rows}
    todo = {j: sum(sheets.is_assigned(r) and not r["grade"] for n in rows for r in sheets.read_rows(sheets.sheet(n, j)))
            for j in people}
    triples, pairs = [], {}
    for n in rows:
        drafted = {r["case_id"] for j in people for r in sheets.read_rows(sheets.sheet(n, j))
                   if r["notes"].startswith(AI_DRAFT)}   # same judgment repeated: not counted in the agreement
        by = {j: {c: g for c, g in sheets.grades(n, j).items() if c not in drafted} for j in people}
        for c in set().union(*by.values()):
            labels = [by[j][c] >= 1 for j in people if c in by[j]]
            if len(labels) == 3:
                triples.append(labels)
        for a, b in combinations(people, 2):
            pairs.setdefault(f"{a}-{b}", []).extend((by[a][c] >= 1, by[b][c] >= 1) for c in by[a].keys() & by[b].keys())
    agreement = {"fleiss": fleiss_kappa(triples) if triples else None, "cases_with_3": len(triples),
                 "pairs": {k: {"cases": len(v), "kappa": cohen_kappa(v) if v else None} for k, v in pairs.items()}}

    status = Counter(e.get("status", "") for n in rows for e in rows[n].values() if e.get("overall") is None
                     and str(e.get("status", "")).startswith(("WAITING", "DISCUSS")))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "provisional": bool(args.provisional and (any(missing.values()) or choice_provisional)),
        "missing": {n: m for n, m in missing.items() if m},
        "progress": {"graded": graded, "to_grade": todo, "pool_cases": sum(len(v) for v in pool_all.values())},
        "agreement": agreement, "s4": {**choice, "run": s4, "provisional": choice_provisional},
        "setups": setups, "needs": needs, "groups": GROUPS, "means": means, "pr": pr, "recall": RECALL_LEVELS,
        "metrics": metrics, "results": results, "rn": rn, "ablation": ablation,
        "grades": {n: {c: g for c, g in qrels.get(n, {}).items()} for n in rows},
    }, ensure_ascii=False) + "\n", encoding="utf-8")
    if not args.provisional:
        write_report(setups, means, metrics, pr, rn, ablation)
    print(f"Wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB)" +
          (f"; PROVISIONAL: {sum(map(len, missing.values()))} ungraded cases" if args.provisional else ""))


if __name__ == "__main__":
    main()
