"""Local web interface: the project, the information needs, every setup's results with their relevance, live search.

    .venv/bin/python src/app.py        then open http://localhost:8765

Needs Solr running (docker compose up -d) for live search. The results of the needs come from app/results.json
(src/export_results.py), so they are the evaluated runs, exactly. Only the standard library is used for the server.
"""
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("HF_HUB_OFFLINE", "1")          # the two models are already in the local cache
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import search                                          # noqa: E402
from export_results import pretty_title                # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
PORT = int(os.environ.get("PORT", 8765))
NEEDS = {n["id"]: n for n in json.loads((ROOT / "eval" / "needs.json").read_text(encoding="utf-8"))["needs"]}
NEED_QUERIES = {n["query"] for n in NEEDS.values()}
LLM_PARTS = {"reform": "query reformulation", "hyde": "HyDE"}   # need texts an LLM wrote for the 12 needs only


def results_file():
    return json.loads((APP / "results.json").read_text(encoding="utf-8"))


def live(query, setup, need_id, rows=10):
    data = results_file()
    run = next((s.get("run", s["id"]) for s in data["setups"] if s["id"] == setup), None)
    if run is None:
        return {"error": f"unknown setup {setup}"}
    need = NEEDS.get(need_id)
    fq = need["filter"] if need and need["query"] == query else None
    start = time.time()
    parts = search.SETUPS[run].get("combine", set())
    missing = sorted(p for p in parts if p in LLM_PARTS) if query not in NEED_QUERIES else []
    note = None
    try:
        if missing:
            # A free query has no saved LLM text: run the same setup without those techniques, and say so.
            kept = parts - set(missing)
            result = search.describe(search.combined(query, fq, kept), rows)
            note = (f"{setup} uses {' and '.join(LLM_PARTS[p] for p in missing)}, whose texts were written by an LLM for "
                    f"the 12 information needs only; this query ran without {'them' if len(missing) > 1 else 'it'} "
                    f"(as S3{' + ' + ', '.join(sorted(kept)) if kept else ''}).")
        else:
            result = search.search(query, run, rows, fq, highlight=True)
    except SystemExit as error:           # S3.1, S3.3 and S4 may use LLM texts saved for the 12 needs only
        return {"error": str(error)}
    except Exception as error:            # Solr not running, model missing, ...
        return {"error": f"{type(error).__name__}: {error}"}
    grades = data["grades"].get(need_id, {}) if need else {}
    snippets = result.get("highlighting", {})
    hits = []
    for rank, doc in enumerate(result["response"]["docs"], 1):
        text = next((s for s in snippets.get(doc["id"], {}).get("facts", []) if s), "")
        hits.append({"rank": rank, "case_id": doc["id"], "title": pretty_title(doc["title"]), "year": doc.get("year"),
                     "states": doc.get("defendants", []), "articles": doc.get("alleged_articles", []),
                     "score": doc.get("score"), "snippet": text, "overall": grades.get(doc["id"]),
                     "url": f"https://hudoc.echr.coe.int/eng?i={doc['id']}"})
    return {"hits": hits, "found": result["response"]["numFound"], "seconds": round(time.time() - start, 2),
            "filter": fq, "run": run, "note": note}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/search":
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            if not q.get("q", "").strip():
                return self.send(400, {"error": "empty query"})
            return self.send(200, live(q["q"].strip(), q.get("setup", "S3"), q.get("need")))
        files = {"/": ("index.html", "text/html; charset=utf-8"),
                 "/results.json": ("results.json", "application/json; charset=utf-8")}
        if url.path not in files or not (APP / files[url.path][0]).exists():
            return self.send(404, {"error": "not found"})
        name, kind = files[url.path]
        self.send(200, (APP / name).read_bytes(), kind)

    def send(self, code, body, kind="application/json; charset=utf-8"):
        payload = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


def main():
    if not (APP / "results.json").exists():
        raise SystemExit("app/results.json is missing: run python src/export_results.py first")
    print("Loading the two models (about 10 s, once)...")
    search.semantic.encode_query("warm-up")                       # so that the first search is not slow
    search.semantic.load_cross_encoder().predict([("warm-up", "warm-up")])
    print(f"Strasbourg Engine interface on http://localhost:{PORT}  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
