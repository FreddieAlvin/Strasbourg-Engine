# Relevance judging guide

Relevance is judged against the **information need** (description and narrative in `needs.json`), not against the
query words: a case can contain every query word and still be not relevant.

## What to judge

Every judge has their own sheets, `eval/judgments/<need>_<initials>.csv` (e.g. `IN1_PP.csv`), one per need, all with
the same cases. The cases are the top 10 of 22 runs: the base setups (S0, S1 lexical, S2 semantic, S3 hybrid), the
techniques added to the hybrid (S3.1-S3.4), every combination of them (candidates for S4) and three runs of an earlier
design (`EVALUATED` in `src/sheets.py`). Nothing in a sheet shows
which run found a case.

**Each case is judged by three of the four judges.** Grade every row of your sheet whose note is not "skip"; rows
marked "skip" are assigned to the other judges or are not evaluated. Any case outside the pool counts as not relevant.

## How to judge one case

1. Read the need's **description** and **narrative** in `eval/needs.json` (keep them open while judging).
2. Read the `snippet`. It only shows passages with the query's words, so a case found by its meaning may have an
   unhelpful one. If it does not settle the question, open `hudoc_url` and read the *Facts* section of the
   judgment ("THE FACTS" / "THE CIRCUMSTANCES OF THE CASE").
3. Fill in the row:
   - `grade`:
     - `2` relevant: the situation in the need is a **central** element of the facts;
     - `1` partially relevant: present but **secondary**, or matches the narrative only in part;
     - `0` not relevant: absent, mentioned only in passing, or a neighbouring situation the narrative excludes.
   - `assessor`: your initials, the same as in the file name.
   - `notes`: one short reason for the grade, for every case.
4. Do not change `case_id`, `hudoc_url` or `snippet`; do not reorder or delete rows.

Edit the CSV in any spreadsheet program (save as CSV, UTF-8, separated by commas) or a text editor.

## Rules that keep the evaluation valid

- **Freeze first:** once judging starts, the queries, descriptions and narratives in `needs.json` do not change.
- **Judge without looking at the rankings:** do not open `eval/runs/` while judging.
- **Independent judges:** each member grades their own sheets alone. Do not open another judge's sheets or the
  `_overall` sheets, and do not discuss cases, until everyone has finished; agreement is measured on these grades.
- **New setups add rows, never remove them:** after a new setup is run, `python src/pool.py` appends and assigns only
  the missing cases to every judge's sheets; existing grades are kept.

## Collective opinion: `<need>_overall.csv`

`python src/qrels.py` writes these sheets itself. The collective grade of a case is the **median** of its three judges:
`0 2 2` -> 2, `0 1 2` -> 1. `WAITING` means two judges differ and the third has not graded the case yet. While a case
has fewer than three grades its overall grade is provisional; the note says how many it has. If the group changes a
grade after discussing it, type it in the overall sheet and write `group` as assessor: those decisions are kept when
the script runs again. Grades whose assessor is `overall` are recomputed, so do not edit those by hand.


## After judging

```
python src/qrels.py       # sheets -> overall sheets -> eval/qrels.txt (TREC format) + agreement between judges
python src/evaluate.py    # qrels + runs -> metrics, tables and precision-recall curves
```
