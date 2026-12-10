"""LLM texts for the experiments S1-reform (query reformulation) and S2-hyde (hypothetical documents).

The LLM is used once, by hand, outside this project: one prompt per experiment, the same for every need, holding only
the query texts. Its answers are saved and never edited, so the experiments can be reproduced without the LLM.
The prompts contain no narrative, ranking or judgment: an LLM that saw them would be told what is relevant.

    eval/llm/prompt_reformulation.md   ->  answer saved as  eval/llm/reformulation.json   {"IN1": ["term", ...], ...}
    eval/llm/prompt_hyde.md            ->  answer saved as  eval/llm/hyde.json            {"IN1": ["paragraph", ...], ...}
    eval/llm/SOURCE.md                     which LLM and version, date, and who ran it (filled in by hand)

Usage:  python src/llm_texts.py prompts    # write the prompts from eval/needs.json
        python src/llm_texts.py check      # check the saved answers
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEEDS = ROOT / "eval" / "needs.json"
FOLDER = ROOT / "eval" / "llm"
TERMS = 8          # reformulation: alternative terms per query
PARAGRAPHS = 3     # HyDE: hypothetical paragraphs per query
WORDS = (40, 150)  # HyDE: accepted paragraph length; the prompt asks for 60 to 100 words

COLLECTION = """The collection holds judgments of the European Court of Human Rights, in English. Only the facts of each case are
searched: numbered paragraphs that tell, in a neutral and formal tone, what happened to the applicant and what the
domestic authorities and courts did."""

REFORMULATION = """You are helping to improve a keyword search engine. {collection}

The search engine only finds exact words (after stemming), so it misses cases that describe the same thing in other
words. For each query below, write exactly {terms} alternative terms that the facts of a relevant case are likely to
use: synonyms, more formal words, more specific or more concrete words. Each term has one to three words.

Rules:
- do not repeat words that are already in the query;
- no names of people, places, countries, cases or laws, and no article numbers;
- no general words that fit almost any case (such as applicant, court, government, complaint, violation);
- apply the same rules to every query.

Queries:
{queries}

Answer with JSON only, with every query identifier as a key and a list of {terms} strings as its value:
{{"IN1": ["...", "..."], "IN2": ["...", "..."]}}
"""

HYDE = """You are helping to improve a search engine that compares the meaning of texts. {collection}

For each query below, write exactly {paragraphs} different paragraphs, each of 60 to 100 words, that could appear in the facts of a
judgment relevant to the query. They are invented examples of the kind of text we want to find, so write them in the
style of the collection: neutral, formal, third person, past tense, telling concrete events. Do not give legal
reasoning or the Court's conclusion.

Rules:
- no real names of people, places, countries, cases or laws, and no article numbers; write "the applicant", "the police";
- no paragraph numbers;
- the {paragraphs} paragraphs of a query describe different situations;
- apply the same rules to every query.

Queries:
{queries}

Answer with JSON only, with every query identifier as a key and a list of {paragraphs} strings as its value:
{{"IN1": ["...", "...", "..."], "IN2": ["...", "...", "..."]}}
"""

SOURCE = """# Source of the LLM texts

Fill in one line per file. Run each prompt once, in a new chat with no files and no earlier conversation, paste it
whole, and save the JSON answer unchanged. If `python src/llm_texts.py check` reports a formal problem (missing need,
wrong number of texts), run the same prompt again and say so here; never edit the texts and never choose between
answers by looking at search results.

| File | LLM and version | Date | Run by | Attempts |
|---|---|---|---|---|
| reformulation.json | | | | |
| hyde.json | | | | |
"""


def load_needs():
    return json.loads(NEEDS.read_text(encoding="utf-8"))["needs"]


def texts_for(name, query):
    """The saved texts of one query. Stops if the file is missing or has a formal problem, or for any other query."""
    path = FOLDER / f"{name}.json"
    if not path.exists():
        raise SystemExit(f"{path.relative_to(ROOT)} is missing - see src/llm_texts.py")
    needs = load_needs()
    texts = json.loads(path.read_text(encoding="utf-8-sig"))
    found = problems(name, texts, needs)
    if found:
        raise SystemExit(f"{path.relative_to(ROOT)}: {'; '.join(found)}")
    need = next((n for n in needs if n["query"] == query), None)
    if need is None:
        raise SystemExit("this setup uses saved LLM texts, which exist only for the queries of eval/needs.json")
    return texts[need["id"]]


def new_terms(query):
    """Reformulation terms that add at least one word to the query (a repeated word would only count twice)."""
    words = set(query.lower().replace("-", " ").split())
    return [t.replace('"', "") for t in texts_for("reformulation", query)
            if set(t.lower().replace("-", " ").split()) - words]


def write_prompts():
    FOLDER.mkdir(parents=True, exist_ok=True)
    queries = "\n".join(f"{n['id']}: {n['query']}" for n in load_needs())
    for name, template in (("reformulation", REFORMULATION), ("hyde", HYDE)):
        path = FOLDER / f"prompt_{name}.md"
        path.write_text(template.format(collection=COLLECTION, queries=queries, terms=TERMS, paragraphs=PARAGRAPHS),
                        encoding="utf-8")
        print(f"-> {path.relative_to(ROOT)}")
    source = FOLDER / "SOURCE.md"
    if not source.exists():
        source.write_text(SOURCE, encoding="utf-8")


def problems(name, texts, needs):
    """Formal problems only: nothing here looks at how good the texts are."""
    found = []
    count = TERMS if name == "reformulation" else PARAGRAPHS
    if not isinstance(texts, dict):
        return ["the file must hold one JSON object"]
    found += [f"{n['id']} is missing" for n in needs if n["id"] not in texts]
    found += [f"{key} is not a need" for key in texts if key not in {n["id"] for n in needs}]
    for need in needs:
        values = texts.get(need["id"], [])
        if need["id"] not in texts:
            continue
        if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
            found.append(f"{need['id']}: must be a list of non-empty strings")
            continue
        if len(values) != count:
            found.append(f"{need['id']}: {len(values)} texts instead of {count}")
        if len({v.strip().lower() for v in values}) != len(values):
            found.append(f"{need['id']}: repeated text")
        for value in values:
            words = len(value.split())
            if name == "reformulation" and words > 3:
                found.append(f"{need['id']}: more than three words: {value!r}")
            if name == "hyde" and not WORDS[0] <= words <= WORDS[1]:
                found.append(f"{need['id']}: a paragraph has {words} words (accepted: {WORDS[0]} to {WORDS[1]})")
    return found


def check():
    needs, ok = load_needs(), True
    for name in ("reformulation", "hyde"):
        path = FOLDER / f"{name}.json"
        if not path.exists():
            print(f"{path.name}: not there yet")
            ok = False
            continue
        try:
            found = problems(name, json.loads(path.read_text(encoding="utf-8-sig")), needs)
        except json.JSONDecodeError as error:
            found = [f"not valid JSON ({error})"]
        print(f"{path.name}: " + ("ok" if not found else "\n  " + "\n  ".join(found)))
        ok &= not found
    return ok


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prompts", "check"])
    if parser.parse_args().action == "prompts":
        write_prompts()
    elif not check():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
