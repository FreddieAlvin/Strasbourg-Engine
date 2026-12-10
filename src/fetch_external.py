"""Download the external datasets linked to the ECtHR collection.

Output (small files, kept in git so prepare.py runs offline and reproducibly):
    data/external/m49.csv              UN M49 country classification (region, sub-region, ISO codes)
    data/external/wikidata_states.csv  Wikidata item (QID) and English label for every M49 country

Sources:
    UN Statistics Division, "Standard country or area codes for statistical use (M49)"
        https://unstats.un.org/unsd/methodology/m49/overview/
    Wikidata (CC0), SPARQL endpoint https://query.wikidata.org/sparql, property P298 (ISO 3166-1 alpha-3)

Usage:  python src/fetch_external.py     (needs internet; run once, or to refresh the files)
"""
from io import StringIO
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "external"
M49_URL = "https://unstats.un.org/unsd/methodology/m49/overview/"
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
HEADERS = {"User-Agent": "StrasbourgEngine/0.1 (student information retrieval project)"}

M49_COLUMNS = {
    "Country or Area": "m49_name",
    "ISO-alpha3 Code": "iso3",
    "M49 Code": "m49_code",
    "Region Name": "region",
    "Sub-region Name": "subregion",
}


def fetch_m49():
    """The M49 overview page holds the full table as HTML; keep the columns we link on."""
    response = requests.get(M49_URL, headers=HEADERS, timeout=60)
    response.raise_for_status()
    table = next(t for t in pd.read_html(StringIO(response.text)) if "ISO-alpha3 Code" in t.columns)
    table = table[list(M49_COLUMNS)].rename(columns=M49_COLUMNS).dropna(subset=["iso3"])
    return table.sort_values("iso3").reset_index(drop=True)


def fetch_wikidata(iso3_codes):
    """One SPARQL query: the Wikidata item whose ISO 3166-1 alpha-3 code (P298) is each M49 code."""
    values = " ".join(f'"{code}"' for code in iso3_codes)
    query = f"""
    SELECT ?iso3 ?item ?itemLabel WHERE {{
      VALUES ?iso3 {{ {values} }}
      ?item wdt:P298 ?iso3 .
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}"""
    response = requests.get(WIKIDATA_SPARQL, params={"query": query, "format": "json"},
                            headers=HEADERS, timeout=120)
    response.raise_for_status()
    rows = [{"iso3": b["iso3"]["value"],
             "wikidata_qid": b["item"]["value"].rsplit("/", 1)[-1],
             "wikidata_label": b["itemLabel"]["value"]}
            for b in response.json()["results"]["bindings"]]
    # An ISO code can point to more than one item (e.g. a historical state); keep the lowest QID number.
    table = pd.DataFrame(rows)
    table["qid_number"] = table["wikidata_qid"].str[1:].astype(int)
    return table.sort_values("qid_number").drop_duplicates("iso3").drop(columns="qid_number").sort_values("iso3")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    m49 = fetch_m49()
    m49.to_csv(OUT_DIR / "m49.csv", index=False)
    print(f"Wrote {len(m49):>4} rows -> data/external/m49.csv")

    wikidata = fetch_wikidata(m49["iso3"])
    wikidata.to_csv(OUT_DIR / "wikidata_states.csv", index=False)
    print(f"Wrote {len(wikidata):>4} rows -> data/external/wikidata_states.csv")


if __name__ == "__main__":
    main()
