"""Run every information need through every retrieval setup and save TREC run files.

Output: eval/runs/<setup>.trec, one line per retrieved case:
    <need id> Q0 <case id> <rank> <score> <setup>      e.g.  IN1 Q0 001-177349 1 14.2 S0

The query text and filter come from eval/needs.json and are identical for every setup (slides 38-39).

Usage:  .venv/bin/python src/run.py         # all setups (S2 and S3 need sentence-transformers)
        python src/run.py S0 S1             # selected setups; the lexical ones run with any Python
"""
import argparse
import json
from pathlib import Path

from search import SETUPS, search

ROOT = Path(__file__).resolve().parents[1]
NEEDS = ROOT / "eval" / "needs.json"
RUNS = ROOT / "eval" / "runs"
DEPTH = 100  # results kept per need: MAP and precision-recall curves need more than the top 10


def load_needs():
    with open(NEEDS, encoding="utf-8") as f:
        return json.load(f)["needs"]


def run_setup(setup, needs):
    lines = []
    # trec_eval sorts by score: similarities and RRF scores are close together and need more digits than BM25.
    digits = 4 if "params" in SETUPS[setup] else 10
    for need in needs:
        docs = search(need["query"], setup, rows=DEPTH, fq=need["filter"])["response"]["docs"]
        lines += [f"{need['id']} Q0 {doc['id']} {rank} {doc['score']:.{digits}f} {setup}"
                  for rank, doc in enumerate(docs, 1)]
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("setups", nargs="*", help=f"any of {', '.join(SETUPS)} (default: all)")
    args = parser.parse_args()
    unknown = [s for s in args.setups if s not in SETUPS]
    if unknown:
        parser.error(f"unknown setup(s): {', '.join(unknown)}")

    needs = load_needs()
    RUNS.mkdir(parents=True, exist_ok=True)
    for setup in args.setups or list(SETUPS):
        lines = run_setup(setup, needs)
        (RUNS / f"{setup}.trec").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{setup}: {len(lines)} lines -> eval/runs/{setup}.trec")


if __name__ == "__main__":
    main()
