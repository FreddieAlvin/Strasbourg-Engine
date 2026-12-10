"""Semantic (dense) and hybrid retrieval.

S2 (scenarios 7-8 of the IR pipelines slides): the query and every fact paragraph are vectors of the same model;
   Solr returns the paragraphs nearest to the query (kNN on the HNSW index of the `paragraphs` core) and a case is
   scored by its best paragraph (max).
S3 (scenario 11): Reciprocal Rank Fusion of the S1 and S2 rankings, score = sum of 1 / (60 + rank). RRF uses only
   ranks, because BM25 scores and vector similarities are not on the same scale. 60 is the value of the original
   RRF paper (Cormack et al., 2009); it is not tuned on our needs.

Experiments (each changes one thing of its base setup; no value below is tuned on our needs):
S2-multi (scenario 8): S2, but a case is scored by the mean of its 3 best paragraphs instead of the best one.
   Hypothesis: a case that is about the topic has several paragraphs on it; a case that only mentions it has one.
S3-rerank (scenario 13): the top 100 of S3 are re-ordered by a cross-encoder, a model that reads the query and a
   paragraph together. It scores each case's 5 paragraphs nearest to the query; the case takes the best score (MaxP).
   Hypothesis: the first stage finds the right cases but cannot order them, because it compares separate vectors.
S2-hyde (scenario 10): S2, but the search vector is the mean of the query vector and the vectors of 3 invented facts
   paragraphs written by an LLM (src/llm_texts.py), as in the HyDE paper (Gao et al., 2022).
   Hypothesis: a legal concept is far from narrative facts; an invented narrative is closer to them.
"""
import math
from functools import lru_cache

import requests

from llm_texts import texts_for

SOLR = "http://localhost:8983/solr"
MODEL = "BAAI/bge-small-en-v1.5"
REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"   # exact model version, for reproducibility
# bge models are trained with this instruction in front of the query (not in front of the passages).
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
PARAGRAPHS = 3000   # nearest paragraphs fetched; they are then grouped by case
RRF_K = 60
FUSION_DEPTH = 1000   # cases taken from the lexical ranking
MULTI = 3             # S2-multi: paragraphs averaged per case
CANDIDATES = 300      # S2-multi: cases re-scored, by best paragraph
CROSS_ENCODER = "cross-encoder/ms-marco-MiniLM-L-6-v2"
CROSS_REVISION = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
RERANK = 100          # S3-rerank: cases re-ordered
PASSAGES = 5          # S3-rerank: paragraphs read per case


@lru_cache(maxsize=1)
def load_model():
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        raise SystemExit("sentence-transformers is not installed here - run this with .venv/bin/python")
    return SentenceTransformer(MODEL, revision=REVISION)


@lru_cache(maxsize=1)
def load_cross_encoder():
    try:
        from sentence_transformers import CrossEncoder
    except ImportError:
        raise SystemExit("sentence-transformers is not installed here - run this with .venv/bin/python")
    return CrossEncoder(CROSS_ENCODER, revision=CROSS_REVISION, max_length=512)


@lru_cache(maxsize=256)
def encode_query(query):
    return tuple(float(x) for x in load_model().encode(QUERY_PREFIX + query, normalize_embeddings=True))


@lru_cache(maxsize=256)
def encode_hyde(query):
    """Mean of the query vector and of the invented paragraphs' vectors (encoded like paragraphs: no prefix)."""
    invented = load_model().encode(texts_for("hyde", query), normalize_embeddings=True)
    vectors = [encode_query(query)] + [[float(x) for x in v] for v in invented]
    mean = [sum(values) / len(vectors) for values in zip(*vectors)]
    norm = math.sqrt(sum(x * x for x in mean))
    return tuple(x / norm for x in mean)


def solr_vector(query, hyde=False):
    return "[" + ",".join(f"{x:.7f}" for x in (encode_hyde if hyde else encode_query)(query)) + "]"


def dense(query, fq=None, paragraphs=PARAGRAPHS, hyde=False):
    """Cases ranked by their best paragraph: [(case id, score, paragraph id)]."""
    vector = solr_vector(query, hyde)
    data = {"q": f"{{!knn f=vector topK={paragraphs}}}{vector}", "rows": paragraphs, "fl": "id,case_id,score"}
    if fq:
        data["fq"] = fq   # Solr applies it before the kNN search, so topK counts only paragraphs that pass it
    response = requests.post(f"{SOLR}/paragraphs/select", data=data)
    response.raise_for_status()
    best = {}
    for doc in response.json()["response"]["docs"]:
        if doc["case_id"] not in best or doc["score"] > best[doc["case_id"]][0]:
            best[doc["case_id"]] = (doc["score"], doc["id"])
    return rank([(case_id, score, paragraph) for case_id, (score, paragraph) in best.items()])


def nearest_paragraphs(query, case_ids, k, fields="id,case_id,score", hyde=False):
    """case id -> its k paragraphs nearest to the query, nearest first (exact, not approximate)."""
    data = {"q": f"{{!func}}vectorSimilarity(FLOAT32,COSINE,vector,{solr_vector(query, hyde)})",
            "fq": "{!terms f=case_id}" + ",".join(case_ids), "rows": 1_000_000, "fl": fields,
            "sort": "score desc, id asc"}
    response = requests.post(f"{SOLR}/paragraphs/select", data=data)
    response.raise_for_status()
    nearest = {case_id: [] for case_id in case_ids}
    for doc in response.json()["response"]["docs"]:
        if len(nearest[doc["case_id"]]) < k:
            nearest[doc["case_id"]].append(doc)
    return nearest


def dense_multi(query, fq=None, hyde=False):
    """S2-multi: cases ranked by the mean similarity of their MULTI best paragraphs (fewer if the case is shorter)."""
    candidates = [case_id for case_id, _, _ in dense(query, fq, hyde=hyde)[:CANDIDATES]]
    rows = []
    for case_id, docs in nearest_paragraphs(query, candidates, MULTI, hyde=hyde).items():
        rows.append((case_id, sum(d["score"] for d in docs) / len(docs), docs[0]["id"]))
    return rank(rows)


def rerank(query, case_ids, hyde=False):
    """S3-rerank: the first RERANK cases re-ordered by the cross-encoder; (case id, score, best paragraph id)."""
    nearest = nearest_paragraphs(query, case_ids[:RERANK], PASSAGES, "id,case_id,text,score", hyde)
    pairs = [(case_id, doc) for case_id, docs in nearest.items() for doc in docs]
    scores = load_cross_encoder().predict([(query, doc["text"]) for _, doc in pairs], batch_size=64)
    best = {}
    for (case_id, doc), score in zip(pairs, scores):
        if case_id not in best or score > best[case_id][0]:
            best[case_id] = (float(score), doc["id"])
    return rank([(case_id, score, paragraph) for case_id, (score, paragraph) in best.items()])


def fuse(*rankings):
    """Reciprocal Rank Fusion of lists of case ids: [(case id, score)]."""
    scores = {}
    for ranking in rankings:
        for position, case_id in enumerate(ranking, 1):
            scores[case_id] = scores.get(case_id, 0.0) + 1 / (RRF_K + position)
    return rank(list(scores.items()))


def rank(rows):
    """Best score first; ties by descending case id, as trec_eval does."""
    return sorted(rows, key=lambda row: (row[1], row[0]), reverse=True)
