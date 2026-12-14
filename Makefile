# Shortcuts for macOS/Linux. On Windows (no make), run the commands shown in README.md.
PY ?= python3

.PHONY: all up down reset fetch prepare embed index smoke runs pool qrels evaluate preview final app deck diagrams

all: up prepare index smoke

up:
	docker compose up -d --wait

down:
	docker compose down

reset:            ## wipe Solr completely (cores + data)
	docker compose down -v

prepare:
	$(PY) src/prepare.py

index:
	$(PY) src/index.py

smoke:
	$(PY) src/search.py "overcrowded cell detention" --rows 5

fetch:            ## refresh data/external/ (needs internet)
	$(PY) src/fetch_external.py

embed:            ## paragraph vectors for S2 and S3 (about 7 min on an M3 Max); then: make index
	.venv/bin/python src/embed.py

runs:             ## every need x every setup -> eval/runs/
	.venv/bin/python src/run.py

pool:             ## judging sheets -> eval/judgments/ (keeps existing grades)
	$(PY) src/pool.py

qrels:            ## all judges' sheets -> overall sheets (median) -> eval/qrels.txt
	$(PY) src/qrels.py

preview: qrels    ## while judging: provisional results for the interface (nothing written to the report)
	$(PY) src/select_s4.py --provisional
	$(PY) src/export_results.py --provisional

final: qrels      ## after judging: choose S4 (IN1-IN7), score S0-S4, interface data, report tables, slides
	$(PY) src/select_s4.py
	$(PY) src/export_results.py
	$(PY) src/evaluate.py --setups S0 S1 S2 S3 S3.1 S3.2 S3.3 S3.4 S4
	$(PY) src/pooled_eval.py S0 S1 S2 S3 S3.1 S3.2 S3.3 S3.4 S4
	$(PY) docs/build_final_deck.py
	$(PY) docs/deck_to_pdf.py

app:              ## the interface on http://localhost:8765 (needs Solr for live search)
	.venv/bin/python src/app.py

deck:
	$(PY) docs/build_final_deck.py
	$(PY) docs/deck_to_pdf.py

evaluate: qrels   ## S0 vs S1, pool and runs = top 10: metrics, LaTeX tables, PR curve, P@10 chart, trec_eval checks
	$(PY) src/evaluate.py --setups S0 S1
	$(PY) src/pooled_eval.py S0 S1
	$(PY) src/plot_p10.py S0 S1
	$(PY) src/trec_eval_check.py

diagrams:         ## data flow and UML diagrams -> report/figures/
	$(PY) src/diagrams.py
