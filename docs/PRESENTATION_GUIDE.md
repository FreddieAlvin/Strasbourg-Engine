# Strasbourg Engine: presentation and Q&A guide

Everything the group needs to know to present the final system and answer questions. Numbers are those produced by
`make final` on 2026-12-14 (`app/results.json`, `report/tables/final_*.tex`). If the judgments change, run
`make final` again and check the numbers marked in this guide.

Group: Pedro Peras (PP), Alexandre Furriel (AF), Rui Peixoto (RP), Ekaterina Mesh (EM).

---

## 1. The project in one minute

- **What:** a search engine over the facts of 11,000 judgments of the European Court of Human Rights (ECtHR).
- **For whom:** lawyers, researchers and NGOs looking for earlier cases whose *facts* match a situation.
- **Why it is hard:**
  - users name a legal concept ("coerced confession"), while the facts describe it in concrete, different words ("the
    policemen beat him to make him sign");
  - many cases mention a topic only as background.
- **What we built:**
  - lexical search (BM25 in Solr);
  - semantic search (paragraph embeddings in Solr);
  - a hybrid of the two;
  - four techniques tested on top of the hybrid;
  - a final setup, S4, chosen by a rule fixed in advance.
- **How we evaluated:**
  - 12 information needs, scored on each setup's top 10;
  - 22 runs pooled, 472 cases;
  - three of four judges per case, collective grade = median;
  - agreement measured with Fleiss and Cohen kappa;
  - scores checked against trec_eval.
- **Main message:**
  - lexical and semantic search find different cases, and their hybrid is the most robust setup;
  - query reformulation is the only technique that helps on both groups of needs;
  - S4 improves on lexical search but **does not confirm** on the five held-out needs: the cross-encoder re-ranker hurts
    in combination.

---

## 2. Data

| Item | Value |
|---|---|
| Dataset | ECtHR-NAACL2021 (Chalkidis et al., NAACL 2021), an enriched version of ECtHR (Chalkidis et al., 2019) |
| Cases | 11,000 English judgments, 2001–2019; splits train 9,000 (2001–2016), dev 1,000, test 1,000 (2017–2019) |
| Per case | facts (list of paragraphs), respondent states, alleged articles, violated articles, silver rationales (52% of cases), gold rationales (50 test cases) |
| Linked data | UN M49 (region and sub-region of the respondent state) and Wikidata (item id); 47 state names, 8 need an alias (e.g. Russia → RUS); all cases linked |
| Documents | 11,000 case documents and 262,580 paragraph documents |
| Shape | median case: 1,033 words and 17 paragraphs; longest: 35,416 words; median paragraph: 46 words |
| Facts | Article 6 (fair trial) alleged in 57% of cases; 90% of cases end in a violation; Eastern Europe has 54% of cases (95% violation rate, against 69–72% for Western and Northern Europe) |
| Quality | no duplicates, nulls or empty facts |

**Pipeline**
1. `fetch_external.py` downloads M49 and Wikidata once, as CSV, so everything after it runs offline.
2. `prepare.py` cleans the facts:
   - removes paragraph numbers and keeps them in `para_no`, because the Court's assessment cites them;
   - normalises whitespace and hyphens (soft hyphens split words);
   - adds article names;
   - links the respondent states;
   - writes the case and paragraph documents.
3. `embed.py` computes the paragraph vectors.
4. `index.py` builds both Solr cores with an explicit schema.

**Why an explicit schema:** Solr's guessed schema typed the article codes as numbers from the first case ("13") and
then rejected "P1-1". It also typed states and outcome as free text, which cannot be faceted.

**Each text field is indexed twice**, through copy fields:
- once with a minimal analyser (tokenizer and lowercase);
- once with an English chain (ASCII folding, lowercase, possessives, stopwords, Porter stemming).

Lowercasing and stemming are therefore left to Solr, and every setup searches the same index.

---

## 3. The information needs

Each need follows the TREC topic format: query, description, and a narrative that says what is relevant, partially
relevant and not relevant.

| Need | Topic | Query |
|---|---|---|
| IN1 | Confessions coerced by police ill-treatment | confession coerced by police beating ill-treatment |
| IN2 | Journalists sanctioned for articles about public figures | journalist convicted defamation article about politician public official |
| IN3 | Unfair trial: restricted access to evidence or witnesses | fair trial no access to classified evidence unable to cross-examine witnesses |
| IN4 | Bans on religious symbols and clothing | ban on wearing religious symbols headscarf veil school workplace |
| IN5 | Overcrowded detention in Southern Europe (M49 filter) | overcrowded prison cells poor sanitary conditions |
| IN6 | Expulsion or extradition to a risk of torture | extradition deportation risk of torture ill-treatment in receiving country |
| IN7 | Civilian casualties of bombardment and shelling | aerial bombardment shelling civilians killed military operation |
| IN8 | Domestic violence not prevented by the authorities | police did not protect woman from violent husband |
| IN9 | Whistleblowers punished | employee dismissed for exposing wrongdoing at work |
| IN10 | Homes affected by industrial pollution | families living next to a polluting factory |
| IN11 | Violence against journalists | reporter attacked or killed because of their work |
| IN12 | Rights of same-sex couples | gay couple refused rights given to married couples |

**Why two groups**
- IN1–IN7 come from the checkpoint and are used to **choose** S4.
- IN8–IN12 were added for the final system and are used to **confirm** it.
- Choosing and scoring on the same needs would overestimate S4.

**Why IN8–IN12 use everyday words**
- Four of the first seven needs were already solved by lexical search (P@10 = 1).
- The new needs test the vocabulary gap.
- This favours semantic search, and we say so as a limitation.
- IN12 is kept as a control, because lexical search already does well on it.

**IN5** has a metadata filter (M49 sub-region Southern Europe, or Cyprus). This shows that the linked data is used in
retrieval.

---

## 4. The setups

| Setup | What it does |
|---|---|
| S0 Baseline | BM25, edismax on `facts title`, minimal analyser (lowercase only). The checkpoint baseline. |
| S1 Lexical | Same query, English analysis chain. The only difference from S0 is the analysis. |
| S2 Semantic | bge-small-en-v1.5 (384 dimensions) vector per fact paragraph; Solr HNSW kNN (cosine), 3,000 nearest paragraphs; a case scores as its best paragraph. |
| S3 Hybrid | Reciprocal Rank Fusion of S1 and S2: score = Σ 1/(60 + rank). |
| S3.1 | S3 + query reformulation: 8 LLM-written alternative terms added to the lexical side as phrases (slop 2), half weight. |
| S3.2 | S3 + multi-paragraph scoring: the semantic side scores a case by the mean of its 3 nearest paragraphs. |
| S3.3 | S3 + HyDE: the semantic side searches with the mean of the query vector and 3 LLM-written hypothetical fact paragraphs. |
| S3.4 | S3 + cross-encoder: the top 100 of S3 are re-ordered by ms-marco-MiniLM-L-6-v2; a case takes the best score of its 5 nearest paragraphs. |
| S4 Final | S3 + every technique whose S3.x beats S3 on mean nDCG@10 over IN1–IN7. Result: reformulation + multi-paragraph + re-ranking. |

**Design answers to have ready**

- **Why paragraphs as the semantic unit?** The encoder reads at most 512 tokens. A median case has about 1,000 words,
  but only 1% of paragraphs exceed 370 words. A paragraph is also a natural unit of meaning in the facts.
- **Is the vector search exact enough?** HNSW is approximate. On IN1–IN7 its top 10 is identical to a brute-force
  search, and 699 of 700 cases in the top 100 match.
- **Why RRF?** BM25 scores and cosine similarities are on different scales. RRF uses only ranks, so nothing needs
  normalising or tuning. We use k = 60, the value from the original paper, not tuned.
- **Why does the hybrid make sense?** S1 and S2 share only 2.9 of their top 10 cases on average, and none at all on
  IN2, IN9 and IN11. They find different cases.
- **Why the same base for every technique?** So the techniques are compared fairly: one change at a time, all on S3.
- **Which LLM?** Gemini.
  - It saw only the query texts: no narratives, rankings or judgments.
  - Its answers are stored unchanged in `eval/llm/`.
  - One answer broke a format rule and was requested again before any run.
  - **TODO:** fill in the exact Gemini version (`eval/llm/SOURCE.md`, the report, slide 9).
- **Parameters:** the same for every need, and none tuned on the needs.
- **How free queries work in the interface:** reformulation and HyDE use texts written for the 12 needs. For any
  other query those steps are skipped, and the interface says so.

**The rule for S4**
- It was written down before any S3.x result was seen.
- It uses nDCG@10 because nDCG counts both the grade and the rank.
- All 16 combinations of the four techniques were run and judged (`S4-*` runs). So whatever the rule chose, S4 already
  had a judged run. This also makes the ablation possible.

**Lexical query-side tests (checkpoint feedback, IN1–IN7, one judge)**

| Variant | P@10 |
|---|---|
| S1 | 0.886 |
| S1a field weights | 0.800–0.814 |
| S1b proximity | 0.671–0.886 (undecided) |
| S1c minimum match | 0.857 |
| S1d BM25 b = 0.5 | 0.843–0.914 (undecided) |
| S1e all combined | 0.771 |

- Intervals appear where some top-10 cases are unjudged.
- None clearly beats S1, so S1 stayed the lexical base.
- A whole-query phrase boost changed no ranking at all.

---

## 5. Evaluation protocol

**Pool**
- Top 10 of 22 runs, over 12 needs: 472 cases to judge.
- The 22 runs are S0–S4, the 16 combinations of techniques, and 3 runs of an earlier design.

**Judging**
- Each case is graded by 3 of the 4 judges.
- Sheets are shuffled and show neither the run nor the rank.
- Grades are 2 (relevant: the situation is central), 1 (partially relevant) and 0 (not relevant), each with a written
  reason.
- Cases are judged against the narrative. The applicant's allegation counts, not the Court's decision.

**Collective grade**
- The median of the three grades (`src/overall.py`).
- If the median falls between two grades, the case is marked "DISCUSS" and the group decides. This did not occur in
  the final data.

**Measures**
- P@5, P@10, MAP@10, MRR and nDCG@10, plus 11-point interpolated precision-recall curves.
- Grades 1 and 2 count as relevant for the binary measures.
- nDCG uses gain = grade.
- Runs are cut at rank 10, so every scored case is judged.

**Verification:** every measure is computed by our code and by trec_eval, with identical results.

**Pool-relative measures**
- Recall, MAP and the PR curves only know the relevant cases found by the pooled runs.
- The ideal ranking for nDCG also depends on the pool. That is why S4's nDCG on IN8–IN12 is 0.55 in the results table
  (pool of 9 setups) but 0.59 in the ablation table (pool of 4 runs).

**Agreement (final)**
- Fleiss kappa = **0.85** over 449 cases with three grades.
- Cohen kappa per pair is between 0.80 and 0.90:

| Pair | kappa |
|---|---|
| PP–AF | 0.81 |
| PP–EM | 0.84 |
| PP–RP | 0.80 |
| AF–EM | 0.90 |
| AF–RP | 0.85 |
| EM–RP | 0.88 |

- Kappa is computed on relevant/not, because that is what the binary measures use. Exact grade agreement is 78%.
- On the Landis and Koch scale, these values are "substantial" to "almost perfect".
- **Kappa paradox, if asked about per-need kappa:**
  - IN5: 96% of cases get the same label, yet kappa ≈ 0. IN1: 91%, yet kappa 0.17.
  - When almost every case is relevant, chance agreement is already very high, so kappa collapses even though the
    judges almost always agree.
  - This is a known property of kappa with skewed prevalence; it does not mean the judges disagree.

---

## 6. Results

Mean values. IN1–IN7 = choose, IN8–IN12 = confirm. Pool = top 10 of the nine setups.

| Setup | P@10 1–7 | MAP@10 1–7 | nDCG@10 1–7 | P@10 8–12 | MAP@10 8–12 | nDCG@10 8–12 |
|---|---|---|---|---|---|---|
| S0 Baseline | 0.871 | 0.400 | 0.865 | 0.280 | 0.235 | 0.371 |
| S1 Lexical | 0.914 | 0.438 | 0.923 | 0.340 | 0.291 | 0.407 |
| S2 Semantic | 0.843 | 0.372 | 0.821 | 0.420 | 0.368 | 0.497 |
| S3 Hybrid | 0.871 | 0.429 | 0.916 | 0.560 | 0.490 | 0.604 |
| S3.1 + reformulation | 0.914 | 0.455 | 0.933 | **0.620** | **0.591** | 0.696 |
| S3.2 + multi-paragraph | **0.943** | **0.473** | **0.962** | 0.540 | 0.444 | 0.596 |
| S3.3 + HyDE | 0.871 | 0.417 | 0.877 | 0.540 | 0.579 | **0.720** |
| S3.4 + cross-encoder | 0.929 | 0.434 | 0.921 | 0.540 | 0.476 | 0.580 |
| S4 Final | 0.929 | 0.434 | 0.920 | 0.500 | 0.428 | 0.550 |

**All 12 needs (nDCG@10):**

| S0 | S1 | S2 | S3 | S3.1 | S3.2 | S3.3 | S3.4 | S4 |
|---|---|---|---|---|---|---|---|---|
| 0.66 | 0.71 | 0.69 | 0.79 | **0.83** | 0.81 | 0.81 | 0.78 | 0.77 |

**nDCG@10 per need:**

| Need | S1 | S2 | S3 | S4 |
|---|---|---|---|---|
| IN1 | 0.96 | 0.89 | 1.00 | 1.00 |
| IN2 | 1.00 | 0.65 | 0.70 | 0.80 |
| IN3 | 0.87 | 0.67 | 0.89 | 0.97 |
| IN4 | 0.84 | 0.57 | 0.88 | 0.75 |
| IN5 | 1.00 | 1.00 | 1.00 | 1.00 |
| IN6 | 1.00 | 1.00 | 1.00 | 1.00 |
| IN7 | 0.79 | 0.97 | 0.93 | 0.92 |
| IN8 | 0.41 | 0.27 | 0.58 | 0.66 |
| IN9 | 0.14 | 0.28 | 0.48 | 0.12 |
| IN10 | 0.59 | 0.65 | 0.91 | 0.71 |
| IN11 | 0.00 | 0.40 | 0.09 | 0.49 |
| IN12 | 0.89 | 0.89 | 0.97 | 0.77 |

**How S4 was chosen (mean nDCG@10 on IN1–IN7):**

| Setup | nDCG@10 | vs S3 | Decision |
|---|---|---|---|
| S3 | 0.916 | (base) | |
| S3.1 | 0.933 | +0.017 | kept |
| S3.2 | 0.962 | +0.046 | kept |
| S3.3 | 0.877 | −0.039 | left out |
| S3.4 | 0.921 | +0.005 | kept |

**Ablation** (each kept technique removed from S4 in turn; pool = these four runs):

| Run | nDCG@10 IN1–IN7 | nDCG@10 IN8–IN12 |
|---|---|---|
| S4 | 0.920 | 0.594 |
| S4 without reformulation | 0.920 | 0.595 |
| S4 without multi-paragraph | 0.921 | 0.585 |
| S4 without re-ranking | **0.962** | **0.762** |

---

## 7. Findings, question by question

**Q1. Does semantic search find relevant cases that lexical search misses?**
- **Yes, on everyday wording; no, on legal wording.**
- On IN8–IN12, S2 beats S1 (nDCG@10 0.50 vs 0.41). On IN11, S1 finds no relevant case at all (0.00), while S2 scores
  0.40.
- On IN1–IN7, S2 is worse (0.82 vs 0.92). The clearest losses are IN2 and IN4, where the facts use the query's legal
  words (defamation, headscarf), which BM25 matches exactly.
- The two top 10s share only 2.9 cases out of 10.

**Q2. Does a hybrid improve on both?**
- **It is the most robust base.**
- On IN8–IN12 it is clearly better than both: 0.60 vs 0.41 and 0.50.
- On IN1–IN7 it matches S1 (0.916 vs 0.923); that group is close to saturated.
- It never collapses the way S1 does on IN11 or S2 does on IN4.

**Q3. Which techniques improve the hybrid?**
- **It depends on the needs, which is a finding in itself.**
- On IN1–IN7: multi-paragraph is best (+0.046), reformulation +0.017, cross-encoder +0.005, and HyDE −0.039.
- On IN8–IN12 the order is reversed: HyDE is best (0.72), then reformulation (0.70). Multi-paragraph (0.60) and the
  cross-encoder (0.58) do not beat S3 (0.60).
- **Only query reformulation beats S3 on both groups.** It brings in words the facts actually use for rare query
  words; "polluting" appears in only 5 cases and "gay" in 11.
- HyDE helps where the query is far from the facts (IN9 whistleblowers: 0.90 AP vs 0.39). It hurts where the query is
  already precise.

**Q4. Is S4 better on needs not used to choose it?**
- **Better than lexical search, but not better than the hybrid.**
- On IN8–IN12, S4 = 0.55, against S1 0.41 and S3 0.60.
- The ablation shows the cause: removing the cross-encoder gives 0.76 on IN8–IN12 and 0.96 on IN1–IN7.
- The cross-encoder alone gained only +0.005, which is noise. It was kept because the rule keeps any gain above zero.
- It is trained on web questions (MS MARCO), not on legal facts. Combined with reformulation and multi-paragraph, it
  re-orders an already good list badly: IN9 0.48 → 0.12, IN12 0.97 → 0.77, IN10 0.91 → 0.71.
- **We did not switch S4 to the version without the re-ranker.** That would mean choosing on the confirm needs, which
  is exactly what the split was meant to prevent. We report it as a finding and a recommendation for future work.

**What we would deploy:** S3 + reformulation + multi-paragraph, without the re-ranker. Present this as a hypothesis to
test on new needs, not as a measured result.

---

## 8. Limitations (say them before being asked)

1. **Few needs:** seven to choose and five to confirm, with no significance test. A +0.005 difference is noise.
2. **Vocabulary:** IN8–IN12 use everyday words on purpose, which favours semantic search.
3. **Design choices that saw rankings:**
   - multi-paragraph scoring was partly motivated by one wrong S2 result on IN4;
   - the LLM prompts were worded after seeing rankings.
4. **Blindness:** the first judge graded part of the pool before the new runs existed, and can recognise the cases
   added later.
5. **Pool-relative measures:** recall, MAP and the PR curves only count judged cases.
6. **AI-assisted judgments.** Be open about this if it is in the report (see section 11):
   - AF's 322 new grades were drafted with an AI assistant;
   - so were the last 17 rows of each of PP, EM and RP (51 rows, 23 cases). Those rows are marked `[AI draft]` and left
     out of the kappa.

---

## 9. Likely questions and suggested answers

**Why BM25 and not TF-IDF?** BM25 is Solr's default and the standard in the lectures. Its term-frequency saturation
and length normalisation suit long, very variable documents (from 50 to 35,000 words).

**Why does S0 lose to S1?** Without stopwords, S0 matches almost every case on function words (IN4: 10,993 matches
against 1,826 for S1), and it does not match word variants (cell/cells). Stemming and stopwords fix both.

**Why not fine-tune the embedding model?** We have no training data with relevance labels. The 12 needs are for
evaluation, and tuning on them would be cheating.

**Why bge-small?** It is small (384 dimensions, fast enough to embed 262,580 paragraphs in about 7 minutes on a
laptop) and strong on retrieval benchmarks for its size. It is pinned to a revision for reproducibility.

**Why 3,000 nearest paragraphs?** Many paragraphs belong to the same case, so we need far more than 10 paragraphs to
get enough distinct cases for the fusion. It is fixed for every need.

**How is semantic search done in Solr?** A `DenseVectorField` (384 dimensions, cosine) in the paragraphs core, queried
with `{!knn}`. Filters such as IN5's sub-region are applied before the vector search.

**What is HyDE?** "Hypothetical Document Embeddings" (Gao et al.). An LLM writes fake documents that would answer the
query; we embed those instead of only the short query, so the search happens in "document space".

**What is a cross-encoder vs a bi-encoder?**
- A bi-encoder (S2) encodes the query and the paragraph separately and compares the vectors. This is fast, and the
  vectors can be precomputed.
- A cross-encoder reads the query and the paragraph together in one pass. This is more precise but slow, so it is only
  used to re-rank the top 100.

**Why median and not majority vote or mean?** With three judges, the median of 0/1/2 is always one of the grades,
and it ignores a single outlier. A mean would invent grades like 1.33.

**Why is MAP so low (≈0.4) when P@10 is high?**
- MAP@10 divides by the number of relevant cases known for the need, which is often more than 10 (IN1 has 45).
- A perfect top 10 therefore still has MAP@10 < 1.
- Compare MAP between setups, not against 1.

**Why do you trust trec_eval agreement?** `src/trec_eval_check.py` runs the official tool on the same runs and qrels.
Every value is identical to our code's (difference 0).

**Did you tune anything on the test needs?** No. The parameters are the same for every need, the rule for S4 was
fixed before the results, and IN8–IN12 were only used to confirm.

**Why not choose S4 by trying all 16 combinations and taking the best?** On seven needs that would overfit badly.
The rule tests each technique on its own. Even so, the ablation shows the rule itself was fragile, so with more time
we would choose on more needs.

**What would you do next?**
- Test S3 + reformulation + multi-paragraph on new needs.
- Replace the web-trained re-ranker with a legal-domain one, or fine-tune it.
- Add more needs and run a significance test (paired randomisation or t-test).
- Learn the fusion weights.

**What about the linked data (M49, Wikidata)?**
- It is used as filters and facets (IN5 uses the sub-region filter).
- It supports the collection analysis: violation rate by sub-region.
- Wikidata ids allow further linking (e.g. population, accession dates).

**Who did what?** **TODO (group):** agree on which member explored which technique and say it the same way. The
course requires an individual idea per member.

---

## 10. Interface and demo

- Start it with `docker compose up -d --wait` (Solr, needed for live search), then `make app`, then open
  http://localhost:8765.
- **Overview:**
  - the setups;
  - mean measures for IN1–IN7, IN8–IN12 and all needs;
  - the PR curves;
  - the choice of S4;
  - judging progress and agreement.
- **Information needs:**
  - the top 10 of any setups side by side, each with its R/N sequence;
  - every case with the collective grade, each judge's grade and reason, the snippet and a HUDOC link.
- **Search:** any text with any setup, live.

**Two-minute demo script**
1. Overview: the results table and the S4 choice.
2. IN11 with S1, S2 and S4 side by side.
   - S1: `NNNNNNNNNN`.
   - S2: three relevant cases.
   - S4: six relevant cases.
3. Open one case: the three judges' reasons and the HUDOC link.
4. Search "police beat him until he signed" with S3. Rank 1 is Samoylov v. Russia, a coerced confession.

---

## 11. Delivery checklist

Done (local, nothing committed):
- [x] All judging sheets complete. `make final` has run, and the report tables, figures, `app/results.json` and the
  deck are regenerated.
- [x] Deck `docs/Strasbourg_Engine_Final.pptx` (19 slides, with speaker notes), generated by
  `docs/build_final_deck.py`.

Still to do by the group:
- [ ] **Review the AI-drafted grades** and decide how to declare them:
  - AF's 322 rows;
  - PP, EM and RP's 17 rows each, marked `[AI draft]` in the notes.
  - If a teammate changes a grade, run `make final` again. If they agree with a grade, they can remove the
    `[AI draft]` tag from the note.
- [x] Report findings (Q1–Q4), abstract, conclusions and authors written; text cut to about 2,050 words and 7 floats
  (estimated 3.6–3.8 pages).
- [ ] Report: compile on Overleaf and check it is at most 4 pages; fill in the dataset licence and access date and
  the Gemini version (TODO comments at the top of `report/main.tex`).
- [ ] Who explored which technique (report and slide 9 notes).
- [ ] 2-minute demo video with subtitles.
- [ ] Commit, push and merge, then submit on Moodle by the deadline.
