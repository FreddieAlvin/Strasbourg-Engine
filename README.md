# Strasbourg Engine

Search system over European Court of Human Rights judgments
([ECtHR-NAACL2021](https://www.kaggle.com/datasets/mathurinache/ecthrnaacl2021), Chalkidis et al., NAACL 2021),
linked to the [UN M49](https://unstats.un.org/unsd/methodology/m49/overview/) country classification and
[Wikidata](https://www.wikidata.org), built on Apache Solr 10.

## Requirements

- Docker Desktop (running)
- Python 3.10+ and `pip install -r requirements.txt`
- Semantic and hybrid search (S2, S3 and their experiments) run in a separate environment, `.venv`, because they need
  sentence-transformers and torch (about 1.3 GB). The two models are downloaded from Hugging Face on first use, at
  pinned revisions: `BAAI/bge-small-en-v1.5` and `cross-encoder/ms-marco-MiniLM-L-6-v2` (91 MB).

## Quick start

macOS/Linux: `make all`. On Windows (PowerShell or Git Bash) run the same steps by hand:

```bash
docker compose up -d --wait        # Solr 10 on http://localhost:8983 with cores "cases" and "paragraphs"
python src/prepare.py              # data/*.jsonl + data/external/*.csv -> data/processed/*.jsonl  (~15 s)
python src/index.py                # rebuild both cores: schema + documents  (~1 min)
python src/search.py "overcrowded cell detention" --rows 5 --setup S1
```

To refresh `data/external/` (needs internet): `python src/fetch_external.py`.

### Semantic and hybrid search (once)

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-semantic.txt
.venv/bin/python src/embed.py                # 262,580 paragraphs -> vectors (about 7 min on an M3 Max)
.venv/bin/python src/index.py paragraphs     # indexes the paragraphs again, with their vectors (about 2 min)
.venv/bin/python src/search.py "police beat him until he signed" --setup S3 --rows 5
```

## Evaluation

```bash
.venv/bin/python src/run.py        # every need x every setup -> eval/runs/<setup>.trec (TREC format, top 100)
python src/judge_sheets.py rebuild # top 10 of the 13 evaluated runs, 3 of 4 judges per case (refused once judging started)
#   ... each judge grades their own sheets, see eval/JUDGING.md ...
python src/qrels.py                # collective grade = median -> <need>_overall.csv -> eval/qrels.txt; agreement (kappa)
python src/evaluate.py --setups S1 S2 S3   # any setups: pool = their top 10; P@k, MAP@10, MRR, nDCG@10, PR curve
make evaluate                      # the checkpoint comparison, S0 vs S1:
#   src/evaluate.py --setups S0 S1   pool = top 10 of S0+S1; runs cut at rank 10
#   src/pooled_eval.py S0 S1         the same with trec_eval (identical values) + pooled R@10
#   src/plot_p10.py S0 S1            P@10 and nDCG@10 per need -> report/figures/p10_ndcg_per_need
#   src/trec_eval_check.py           P@10 and strict P@10 (grade 2 only) for all setups
```

Method: each setup is scored on its top-10 list; the relevant cases known for a need are those in the top 10 of the
compared setups, so MAP, recall and PR curves are relative to that pool. `evaluate.py` stops when a case of the pool
has no grade. `python src/qrels.py --judge PP` gives the first judge's grades alone (the checkpoint judgments).

**State:** 449 cases over 12 needs, three judges each. Only the first judge's 121 checkpoint grades exist so far, so
there are no results yet for S2, S3, the experiments and S4. IN1-IN7 choose S4; IN8-IN12 confirm it.

Report figures: `python src/diagrams.py` (data flow and UML diagrams); the notebooks write the other figures and
tables to `report/figures/` (PDF + PNG) and `report/tables/` (LaTeX). The report is `report/main.tex` (ACM
two-column template; compile on Overleaf).

`docker compose down` stops Solr and keeps the index. `docker compose down -v` wipes it.

## Layout

| Path | Content |
|---|---|
| `data/` | raw splits from Kaggle (`train/dev/test.jsonl`); `data/processed/` is generated and gitignored |
| `data/external/` | linked datasets: `m49.csv` (UN M49 regions), `wikidata_states.csv` (Wikidata items) |
| `src/fetch_external.py` | downloads the two external datasets |
| `src/prepare.py` | cleaning and document building: strips paragraph numbers (kept as `para_no`), normalises hyphen look-alikes, adds ECHR article names, intro and rationale fields, links each respondent state to M49 and Wikidata, builds one document per paragraph, and prints a collection report |
| `src/index.py` | resets a core, applies the schema and posts the documents (`--schemaless` for the smoke test) |
| `src/search.py` | query CLI and all retrieval setups (`SETUPS`) |
| `src/embed.py`, `src/semantic.py` | paragraph vectors; semantic search, RRF, multi-paragraph scoring, HyDE, cross-encoder |
| `src/llm_texts.py`, `eval/llm/` | prompts and saved LLM answers for S1-reform and S2-hyde, with their source (`SOURCE.md`) |
| `src/run.py`, `src/evaluate.py`, `src/pooled_eval.py`, `src/trec_eval_check.py` | TREC runs and metrics (see above) |
| `src/sheets.py`, `src/pool.py`, `src/judge_sheets.py`, `src/overall.py`, `src/qrels.py` | judging sheets, assignment of judges, collective grades, qrels, agreement |
| `src/diagrams.py` | data flow diagram and UML class diagram for the report |
| `solr/schema_*.json` | Schema API definitions, one per core |
| `eval/needs.json` | information needs (id, query, description, narrative, filter) |
| `eval/JUDGING.md`, `eval/judgments/` | judging guide; one sheet per need and judge (`IN1_PP.csv`), collective grade in `IN1_overall.csv` |
| `eval/runs/` | TREC runs per setup |
| `notebooks/` | `01_data_exploration` (characterization, keywords, LaTeX tables), `02_retrieval_demo` (query features) |
| `docs/` | slides of the final system: `build_final_deck.py`, `deck_kit.py` (helpers) and the `.pptx` |
| `report/` | `main.tex`, `references.bib`, `figures/` (PDF + PNG), `tables/` (LaTeX) |

## Documents

- **cases** (11,000): one per judgment. Fields: `title`, `case_no`, `judgment_date`/`year`, `split`, `defendants`,
  linked `defendant_iso3`/`defendant_region`/`defendant_subregion`/`defendant_wikidata`, `applicants`, `alleged_articles`, `violated_articles`, `alleged_article_names`, `violated_article_names`, `outcome`,
  `facts` (paragraphs), `facts_intro` (first 3 paragraphs), `rationale_text` (paragraphs the Court relied on),
  `silver_rationales`/`gold_rationales` (their positions), `para_numbers` (original paragraph numbers, which
  `court_assessment_references` cite), `n_paragraphs`, `n_words`. Copy fields `title_en`, `facts_en`,
  `facts_intro_en`, `rationale_en` hold the same text with English analysis (`text_en_stem`).
- **paragraphs** (262,580): one per fact paragraph (`{case_id}_p{position}`), with `case_id`, `position`, original
  `para_no`, `text`, `is_rationale`, the case's `title`, `year`, `defendants`, `defendant_iso3`, `defendant_subregion`,
  articles and `outcome` for filtering, and `vector` (384 dimensions, cosine) for semantic search.

## Retrieval setups

Base setups:

| Setup | Type | How it ranks cases |
|---|---|---|
| S0 | lexical baseline | `text_basic` (tokenizer + lowercase), edismax, `qf=facts title`, BM25 |
| S1 | lexical | same query on `facts_en title_en`: + ASCII folding, possessives, stopwords, Porter stemming |
| S2 | semantic | `bge-small-en-v1.5` vector per fact paragraph, kNN in the `paragraphs` core, case = best paragraph |
| S3 | hybrid | Reciprocal Rank Fusion (k = 60) of S1 and S2 |

Experiments (one change on one base setup) and candidates for the final setup S4:

| Setup | Base | Change |
|---|---|---|
| S1-reform | S1 | 8 alternative terms per query written by an LLM, as phrases (slop 2), half weight |
| S2-multi | S2 | mean of the 3 best paragraphs of a case |
| S2-hyde | S2 | search vector = mean of the query and 3 invented facts paragraphs written by an LLM |
| S3-rerank | S3 | top 100 re-ordered by a cross-encoder (best of the 5 nearest paragraphs of a case) |
| S4-all | - | RRF of (S1-reform) and (S2 with HyDE and multi), then the cross-encoder |
| S4-no-reform, -hyde, -multi, -rerank | S4-all | without that technique (ablation) |

Lexical tests made after the checkpoint (not in the judging pool): S1a field weights, S1b word-pair proximity, S1c
minimum match, S1d BM25 b = 0.5, S1e all of S1a and S1c plus a whole-query phrase boost (the checkpoint's old "S2").

Every setup receives the same query text and the same parameters for all needs. No parameter was tuned on the needs.
Older names, as in the checkpoint material: S2 = S1e, D1 = S2, H1 = S3.

## Notes

- Solr 10 starts in SolrCloud mode by default; the compose file runs it in `--user-managed` (standalone) mode,
  which is what pre-created cores and the course tutorial use.
- Schemaless smoke test (`python src/index.py cases --schemaless`) fails: Solr guesses the article fields as
  numbers from the first case (`"13"`, `"8"`) and then rejects `"P1-1"`, and it types `defendants`/`outcome` as
  free text (no faceting). Hence the explicit schema.
