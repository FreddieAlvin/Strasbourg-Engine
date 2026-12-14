"""Run a free-text query against the cases core with a named retrieval setup.

Usage:
    python src/search.py "overcrowded cell detention"
    python src/search.py "overcrowded cell detention" --setup S0 --rows 5 --fq "defendants:RUSSIA"

New setups are added to SETUPS; every setup is run with the same
query string, so results stay comparable across setups.
"""
import argparse
import itertools
import json
import re
from pathlib import Path

import requests

import semantic
from llm_texts import new_terms

SOLR = "http://localhost:8983/solr"

# Base setups of the final system: S1 lexical, S2 semantic, S3 hybrid (S0 = first baseline).
# S1a-S1e are lexical experiments on S1. The experiments of the final system are variants of one base setup.
SETUPS = {
    # S0 - baseline: standard tokenizer + lowercase, BM25, no boosts.
    "S0": {
        "core": "cases",
        "params": {
            "defType": "edismax",
            "qf": "facts title",
        },
    },
    # S1 - S0 with English analysis (text_en_stem: ASCII folding, stopwords, Porter stemming).
    #      Same fields and parameters as S0, so any difference comes from the analyzer alone.
    "S1": {
        "core": "cases",
        "params": {
            "defType": "edismax",
            "qf": "facts_en title_en",
        },
    },
    # Ablation of query-side (retrieval) features: each S1x is S1 plus ONE change, so S1 vs S1x isolates it.
    # S1a - S1 + field weights. Hypothesis: the first paragraphs (who the applicant is, what happened) and the
    #       paragraphs the Court relied on (silver rationales) describe the core facts, so a match there is
    #       stronger evidence than a match in a background paragraph. facts_en stays in qf so every paragraph
    #       still matches; the two subsets add weight on top.
    "S1a": {
        "core": "cases",
        "params": {
            "defType": "edismax",
            "qf": "facts_en facts_intro_en^1.5 rationale_en^1.5 title_en",
        },
    },
    # S1b - S1 + phrase/proximity boost. Hypothesis: a case where the query words occur close together
    #       ("cross-examine witnesses", "classified evidence") is about that situation, while a case that has the
    #       same words scattered over 100 paragraphs only mentions them. Phrase boosts reorder but never add or
    #       remove matches.
    #       pf (S1e) turns the WHOLE query into one phrase ("fair trial ? access ? classifi evid unabl ? cross examin
    #       wit"~3): 8-10 words within 3 positions never occur, so with pf alone the top 100 of every need was
    #       identical to S1. pf2 instead adds one phrase per pair of adjacent query words ("classifi evid"~3,
    #       "cross examin"~3), which does occur in the facts.
    "S1b": {
        "core": "cases",
        "params": {
            "defType": "edismax",
            "qf": "facts_en title_en",
            "pf2": "facts_en^2",
            "ps2": "3",
        },
    },
    # S1c - S1 + minimum match. Hypothesis: by default (q.op=OR) a case matching one query word is a match, so
    #       long queries retrieve thousands of loosely related cases. mm: up to 2 terms all are required, 3-5
    #       terms may miss one, longer queries need 60% (Solr rounds percentages down, so a plain "60%" would
    #       require only 1 of 3 terms). Unlike pf, mm removes cases from the result list.
    "S1c": {
        "core": "cases",
        "params": {
            "defType": "edismax",
            "qf": "facts_en title_en",
            "mm": "2<-1 5<60%",
        },
    },
    # S1d - S1 + weaker BM25 length normalisation (b = 0.5 instead of 0.75; k1 stays 1.2). Hypothesis: judgments
    #       vary about 30x in length, and a long judgment is mostly long because it records the same events in more
    #       detail (verbosity), not because it covers more topics (scope), so the default b penalises it too much.
    #       In Solr k1 and b belong to the field type, so S1d searches copies analysed exactly like facts_en/title_en
    #       but scored with b = 0.5 (text_en_stem_b05 in solr/schema_cases.json).
    "S1d": {
        "core": "cases",
        "params": {
            "defType": "edismax",
            "qf": "facts_en_b05 title_en_b05",
        },
    },
    # S1e - S1 plus query-side features:
    #      field boosts: the first paragraphs (applicant and background) and the paragraphs the Court relied on
    #      count more than the rest of the facts; the title is mostly names, so it gets no boost;
    #      phrase boost: query terms appearing close together (within 3 positions) in the facts score higher;
    #      minimum match: up to 2 terms all are required, 3-5 terms may miss one, longer queries need 60%
    #      (Solr rounds percentages down, so a plain "60%" would require only 1 of 3 terms).
    "S1e": {
        "core": "cases",
        "params": {
            "defType": "edismax",
            "qf": "facts_en facts_intro_en^1.5 rationale_en^1.5 title_en",
            "pf": "facts_en^2",
            "ps": "3",
            "mm": "2<-1 5<60%",
        },
    },
    # S2 - semantic: each case is scored by its paragraph nearest in meaning to the query (src/semantic.py).
    "S2": {"core": "paragraphs", "dense": True},
    # S3 - hybrid: Reciprocal Rank Fusion of S1 (words) and S2 (meaning).
    "S3": {"core": "cases", "hybrid": ["S1", "S2"]},
    # Experiments on S2 and S3 (src/semantic.py).
    "S2-multi": {"core": "paragraphs", "multi": True},
    "S2-hyde": {"core": "paragraphs", "dense": True, "hyde": True},
    # S1-reform - S1 plus 8 alternative terms written by an LLM (src/llm_texts.py), as phrases (slop 2), with half the
    # weight of the query. Hypothesis: the users' words ("polluting", "gay") are rare in the facts. 0.5 is not tuned.
    "S1-reform": {"core": "cases", "reform": True},
    # S4 - the techniques combined: RRF of (S1 or S1-reform) and (S2 with or without HyDE and multi), then the
    # cross-encoder. S4-all has the four; each other candidate leaves one out.
    "S4-all": {"core": "cases", "combine": {"reform", "hyde", "multi", "rerank"}},
    "S4-no-reform": {"core": "cases", "combine": {"hyde", "multi", "rerank"}},
    "S4-no-hyde": {"core": "cases", "combine": {"reform", "multi", "rerank"}},
    "S4-no-multi": {"core": "cases", "combine": {"reform", "hyde", "rerank"}},
    "S4-no-rerank": {"core": "cases", "combine": {"reform", "hyde", "multi"}},
}

# Final design: every technique is tested on the hybrid S3, so the four are compared with the same base.
#   S3.1 = S3 + query reformulation (on its lexical side)     S3.2 = S3 + multi-paragraph scoring (semantic side)
#   S3.3 = S3 + HyDE (semantic side)                         S3.4 = S3 + cross-encoder re-ranking (after the fusion)
# S4 = S3 + the techniques whose S3.x beat S3 (src/select_s4.py, rule fixed before any result was seen).
TECHNIQUES = {"S3.1": "reform", "S3.2": "multi", "S3.3": "hyde", "S3.4": "rerank"}
for _name, _part in TECHNIQUES.items():
    SETUPS[_name] = {"core": "cases", "combine": {_part}}
# Every pair of techniques, so that whichever S4 is chosen has its cases judged (the sets of 3 and 4 exist above).
for _pair in itertools.combinations(TECHNIQUES.values(), 2):
    SETUPS["S4-" + "-".join(_pair)] = {"core": "cases", "combine": set(_pair)}
S4_CHOICE = Path(__file__).resolve().parents[1] / "eval" / "s4.json"
if S4_CHOICE.exists():
    SETUPS["S4"] = {"core": "cases", "combine": set(json.loads(S4_CHOICE.read_text(encoding="utf-8"))["techniques"])}

FIELDS = "id,title,year,defendants,alleged_articles,score"


def describe(ranked, rows):
    """A Solr-like result for a ranking computed here: [(case id, score, best paragraph id or None)]."""
    top = ranked[:rows]
    ids, paragraphs = [r[0] for r in top], [r[2] for r in top if r[2]]
    cases = fetch("cases", ids, FIELDS.replace(",score", ""))
    texts = fetch("paragraphs", paragraphs, "id,text")
    return {
        "response": {"numFound": len(ranked), "docs": [{**cases[c], "score": score} for c, score, _ in top]},
        "highlighting": {c: {"facts": [texts[p]["text"][:220]] if p else []} for c, _, p in top},
    }


def fetch(core, ids, fields):
    if not ids:
        return {}
    data = {"q": "*:*", "fq": "{!terms f=id}" + ",".join(ids), "rows": len(ids), "fl": fields}
    response = requests.post(f"{SOLR}/{core}/select", data=data)
    response.raise_for_status()
    return {doc["id"]: doc for doc in response.json()["response"]["docs"]}


def reformulated(query, rows, fq):
    phrases = " ".join(f'"{term}"' for term in new_terms(query))
    data = {"q": "{!bool should=$original should=$extra}", "rows": rows, "fl": FIELDS,
            "original": "{!edismax qf='facts_en title_en' v=$words}", "words": query,
            "extra": "{!boost b=0.5 v=$expansion}",
            "expansion": "{!edismax qf='facts_en title_en' qs=2 v=$phrases}", "phrases": phrases}
    if fq:
        data["fq"] = fq
    response = requests.post(f"{SOLR}/cases/select", data=data)
    response.raise_for_status()
    return response.json()


def combined(query, fq, parts):
    """S4: fused lexical and semantic rankings, re-ordered by the cross-encoder; (case id, score, paragraph id)."""
    hyde = "hyde" in parts
    words = search(query, "S1-reform" if "reform" in parts else "S1", semantic.FUSION_DEPTH, fq)["response"]["docs"]
    meaning = (semantic.dense_multi if "multi" in parts else semantic.dense)(query, fq, hyde=hyde)
    evidence = {case_id: paragraph for case_id, _, paragraph in meaning}
    fused = semantic.fuse([d["id"] for d in words], [case_id for case_id, _, _ in meaning])
    if "rerank" in parts:
        return semantic.rerank(query, [case_id for case_id, _ in fused], hyde=hyde)
    return [(case_id, score, evidence.get(case_id)) for case_id, score in fused]


def search(query, setup="S0", rows=10, fq=None, highlight=False):
    cfg = SETUPS[setup]
    if cfg.get("reform"):
        return reformulated(query, rows, fq)
    if cfg.get("combine"):
        return describe(combined(query, fq, cfg["combine"]), rows)
    if cfg.get("dense"):
        return describe(semantic.dense(query, fq, hyde=cfg.get("hyde", False)), rows)
    if cfg.get("multi"):
        return describe(semantic.dense_multi(query, fq), rows)
    if cfg.get("rerank"):
        first = [d["id"] for d in search(query, cfg["rerank"], semantic.RERANK, fq)["response"]["docs"]]
        return describe(semantic.rerank(query, first), rows)
    if cfg.get("hybrid"):
        lexical, dense = cfg["hybrid"]
        words = [d["id"] for d in search(query, lexical, semantic.FUSION_DEPTH, fq)["response"]["docs"]]
        meaning = semantic.dense(query, fq)
        evidence = {case_id: paragraph for case_id, _, paragraph in meaning}
        fused = semantic.fuse(words, [case_id for case_id, _, _ in meaning])
        return describe([(case_id, score, evidence.get(case_id)) for case_id, score in fused], rows)
    params = {
        "q": query,
        "rows": rows,
        "fl": FIELDS,
        **cfg["params"],
    }
    if fq:
        params["fq"] = fq
    if highlight:
        # Snippets come from the stored `facts` field. hl.q re-parses the query against `facts`, because the
        # S1/S1e terms are stemmed for `facts_en` ("overcrowd") and would not match the words stored in `facts`.
        params.update({"hl": "true", "hl.fl": "facts", "hl.snippets": 1, "hl.fragsize": 220,
                       "hl.q": "{!edismax qf=facts v=$hlq}", "hl.qparser": "lucene", "hlq": query,
                       "hl.tag.pre": "[", "hl.tag.post": "]"})
    response = requests.get(f"{SOLR}/{cfg['core']}/select", params=params)
    response.raise_for_status()
    return response.json()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--setup", default="S0", choices=list(SETUPS))
    parser.add_argument("--rows", type=int, default=10)
    parser.add_argument("--fq", action="append", help="filter query, e.g. defendants:RUSSIA (repeatable)")
    args = parser.parse_args()

    result = search(args.query, args.setup, args.rows, args.fq, highlight=True)
    print(f"{result['response']['numFound']} matching cases  [setup {args.setup}]\n")
    snippets = result.get("highlighting", {})
    for rank, doc in enumerate(result["response"]["docs"], 1):
        print(f"{rank:2}. {doc['score']:6.4g}  {doc['id']}  {doc['title']} ({doc['year']})  "
              f"art. {','.join(doc.get('alleged_articles', [])) or '-'}")
        snippet = next((s for s in snippets.get(doc["id"], {}).get("facts", []) if s), "")
        if snippet:
            print("        " + re.sub(r"\s+", " ", snippet))


if __name__ == "__main__":
    main()
