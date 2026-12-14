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
python src/pool.py                 # adds the top 10 of new runs to the judging sheets, 3 of 4 judges per new case
#   ... each judge grades their own sheets, see eval/JUDGING.md ...
make preview                       # while judging: provisional results for the interface; nothing written to the report
make final                         # after judging, in this order:
#   src/qrels.py                     collective grade = median -> <need>_overall.csv -> eval/qrels.txt; agreement
#   src/select_s4.py                 S4 = S3 + every technique whose S3.x beats S3 on mean nDCG@10, IN1-IN7
#   src/export_results.py            app/results.json; report/tables/final_*.tex; report/figures/pr_final.*
#   src/evaluate.py, pooled_eval.py  the same scores by our code and by trec_eval (identical)
#   docs/build_final_deck.py         slides with the results
make app                           # the interface (below)
```

Method: each setup is scored on its top-10 list; the relevant cases known for a need are those in the top 10 of the
compared setups, so MAP, recall and PR curves are relative to that pool. Every final script stops when a case of the
pool has no final grade; `--provisional` (used by `make preview`) counts those as not relevant and says so.
IN1-IN7 choose S4; IN8-IN12 confirm it. The checkpoint comparison (S0 vs S1, one judge) is frozen in the report as
`report/tables/checkpoint_*.tex` and `report/figures/pr_checkpoint.pdf`.

## Interface

```bash
docker compose up -d --wait        # Solr, for live search
make app                           # = .venv/bin/python src/app.py, then open http://localhost:8765
```

- **Overview**: the pipeline, the setups, mean P@10 / MAP@10 / nDCG@10 / MRR for IN1-IN7, IN8-IN12 or all needs,
  precision-recall curves, the choice of S4, judging progress and agreement.
- **Information needs**: each need with its query and narrative; the top 10 of any setups side by side; each case with
  its collective grade, every judge's grade and reason, the snippet and a link to HUDOC.
- **Search**: live search of any text with any setup; choosing a need uses its query and filter and shows the grade of
  each case. Query reformulation (S3.1) and HyDE (S3.3) use texts an LLM wrote for the 12 needs, so for any other query
  those setups (and S4, if it keeps them) run without that step, and the page says so.

The results of the needs come from `app/results.json`, so they are exactly the evaluated runs. While judging is going
on the interface says that its results are provisional.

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
| `src/select_s4.py`, `src/export_results.py` | choice of S4; everything the interface and the report show |
| `src/app.py`, `app/index.html`, `app/results.json` | the interface (standard-library server, one page) |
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

| Setup | Type | How it ranks cases |
|---|---|---|
| S0 | lexical baseline | `text_basic` (tokenizer + lowercase), edismax, `qf=facts title`, BM25 (the checkpoint baseline) |
| S1 | lexical | same query on `facts_en title_en`: + ASCII folding, possessives, stopwords, Porter stemming |
| S2 | semantic | `bge-small-en-v1.5` vector per fact paragraph, kNN in the `paragraphs` core, case = best paragraph |
| S3 | hybrid | Reciprocal Rank Fusion (k = 60) of S1 and S2 |
| S3.1 | S3 + query reformulation | 8 alternative terms per query written by an LLM, added to the lexical side as phrases (slop 2), half weight |
| S3.2 | S3 + multi-paragraph scoring | the semantic side scores a case by the mean of its 3 nearest paragraphs |
| S3.3 | S3 + HyDE | the semantic side searches with the mean of the query and 3 invented facts paragraphs written by an LLM |
| S3.4 | S3 + cross-encoder | the top 100 re-ordered by a cross-encoder (best of the 5 nearest paragraphs of a case) |
| S4 | final | S3 + the techniques whose S3.x beat S3 (`eval/s4.json`, written by `src/select_s4.py`) |

Each technique is tested on the same base, S3. The rule that chooses S4 was fixed before any result was seen: a
technique is kept if its S3.x has a higher mean nDCG@10 than S3 on IN1-IN7. All 16 combinations of the four
techniques were run and judged (`S4-*` runs), so S4 is judged whichever techniques are kept, and its run is the run of
that combination.

Other runs, kept because their top 10 is in the judging pool: S1-reform, S2-multi, S2-hyde (each technique on its own
base, the first design). Lexical tests made after the checkpoint, not in the pool: S1a field weights, S1b word-pair
proximity, S1c minimum match, S1d BM25 b = 0.5, S1e all of S1a and S1c plus a whole-query phrase boost.

Every setup receives the same query text and the same parameters for all needs. No parameter was tuned on the needs.
Older names, as in the checkpoint material: S2 = S1e, D1 = S2, H1 = S3, S3-rerank = S3.4.

## Notes

- Solr 10 starts in SolrCloud mode by default; the compose file runs it in `--user-managed` (standalone) mode,
  which is what pre-created cores and the course tutorial use.
- Schemaless smoke test (`python src/index.py cases --schemaless`) fails: Solr guesses the article fields as
  numbers from the first case (`"13"`, `"8"`) and then rejects `"P1-1"`, and it types `defendants`/`outcome` as
  free text (no faceting). Hence the explicit schema.
