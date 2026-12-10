"""Cross-check src/evaluate.py with trec_eval (through pytrec_eval, which wraps trec_eval's C code).

Input:  eval/qrels.txt, eval/runs/<setup>.trec, eval/results/metrics.csv
Output: printed table of P@10, nDCG@10 and MRR per need and setup, as computed by trec_eval,
        with the largest difference from evaluate.py; the same P@10 with only grade 2 counted as relevant.

Usage:  pip install pytrec_eval-terrier
        python src/trec_eval_check.py
"""
from collections import defaultdict
from pathlib import Path

import pandas as pd
import pytrec_eval

ROOT = Path(__file__).resolve().parents[1]
MEASURES = {"P_10", "ndcg_cut_10", "recip_rank"}


def read_qrels(path):
    qrels = defaultdict(dict)
    for line in path.read_text(encoding="utf-8").splitlines():
        need, _, case_id, grade = line.split()
        qrels[need][case_id] = int(grade)
    return qrels


def read_run(path):
    run = defaultdict(dict)
    for line in path.read_text(encoding="utf-8").splitlines():
        need, _, case_id, _, score, _ = line.split()
        run[need][case_id] = float(score)
    return run


def main():
    qrels = read_qrels(ROOT / "eval" / "qrels.txt")
    ours = pd.read_csv(ROOT / "eval" / "results" / "metrics.csv").set_index(["setup", "need"])
    rows = []
    for path in sorted((ROOT / "eval" / "runs").glob("*.trec")):
        run = read_run(path)
        lenient = pytrec_eval.RelevanceEvaluator(qrels, MEASURES, relevance_level=1).evaluate(run)
        strict = pytrec_eval.RelevanceEvaluator(qrels, {"P_10"}, relevance_level=2).evaluate(run)
        for need, m in sorted(lenient.items()):
            rows.append({"setup": path.stem, "need": need, "P@10": m["P_10"], "nDCG@10": m["ndcg_cut_10"],
                         "MRR": m["recip_rank"], "strict P@10": strict[need]["P_10"]})
    table = pd.DataFrame(rows).set_index(["setup", "need"])

    diff = (table["P@10"] - ours["P@10"]).abs().max()
    print(f"trec_eval vs evaluate.py, largest P@10 difference: {diff:.4f}")
    # nDCG differs by design: this script uses every judged case (of all setups) for the ideal ranking, while
    # evaluate.py and pooled_eval.py use the pool of the compared setups only. P@10 does not depend on the pool.
    # The exact cross-check of the slide numbers (MAP, nDCG, PR curve) is src/pooled_eval.py.
    print(f"largest nDCG@10 difference (different pool: all judged cases here): "
          f"{(table['nDCG@10'] - ours['nDCG@10']).abs().max():.4f}\n")
    for measure in ["P@10", "strict P@10"]:
        pivot = table[measure].unstack("setup")
        pivot.loc["mean"] = pivot.mean()
        print(f"{measure} (trec_eval){' - only grade 2 counts' if measure.startswith('strict') else ''}")
        print(pivot.round(2).to_string(), "\n")


if __name__ == "__main__":
    main()
