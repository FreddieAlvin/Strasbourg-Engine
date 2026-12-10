"""Draw the report diagrams with matplotlib (no Graphviz needed).

Output: report/figures/pipeline_dfd.{pdf,png}   data flow diagram of the pipeline (slide 22)
        report/figures/domain_uml.{pdf,png}     UML class diagram of the domain model (slide 21)

Usage:  python src/diagrams.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "report" / "figures"

INK = "#222222"
COLORS = {"entity": "#dbe7f5", "process": "#fde9c9", "store": "#e3f1df", "class": "#f4f4f4"}


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Wrote report/figures/{name}.pdf and .png")


def arrow(ax, start, end, label="", offset=(0, 0.12), rad=0.0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=11, color=INK, lw=0.9,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
    if label:
        x, y = (start[0] + end[0]) / 2 + offset[0], (start[1] + end[1]) / 2 + offset[1]
        ax.text(x, y, label, ha="center", va="center", fontsize=6.5, style="italic", color="#444444",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.6))


# ---------------------------------------------------------------- data flow diagram

def entity(ax, x, y, w, h, text):
    """External entity: a plain rectangle (source or destination of data)."""
    ax.add_patch(Rectangle((x, y), w, h, facecolor=COLORS["entity"], edgecolor=INK, lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7.5)


def process(ax, x, y, w, h, title, tool):
    """Process: a rounded box with the operation and the program that implements it."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.15",
                                facecolor=COLORS["process"], edgecolor=INK, lw=1))
    ax.text(x + w / 2, y + h * 0.62, title, ha="center", va="center", fontsize=7.5, weight="bold")
    ax.text(x + w / 2, y + h * 0.27, tool, ha="center", va="center", fontsize=6.5, family="monospace")


def store(ax, x, y, w, h, title, detail):
    """Data store: an open-ended box (top and bottom lines only), as in Gane-Sarson DFD notation."""
    ax.add_patch(Rectangle((x, y), w, h, facecolor=COLORS["store"], edgecolor="none"))
    ax.plot([x, x + w], [y + h, y + h], color=INK, lw=1)
    ax.plot([x, x + w], [y, y], color=INK, lw=1)
    ax.plot([x, x], [y, y + h], color=INK, lw=1)
    ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=7, family="monospace")
    ax.text(x + w / 2, y + h * 0.28, detail, ha="center", va="center", fontsize=6.3, color="#444444")


def draw_dfd():
    fig, ax = plt.subplots(figsize=(13, 6.2))
    ax.set_xlim(0, 26)
    ax.set_ylim(0, 12.4)
    ax.axis("off")

    # External entities (left) and data acquisition
    entity(ax, 0.2, 10.0, 3.6, 1.4, "ECtHR-NAACL2021\n(Kaggle / Internet Archive)")
    entity(ax, 0.2, 6.6, 3.6, 1.2, "UN Statistics Division\n(M49 classification)")
    entity(ax, 0.2, 4.6, 3.6, 1.2, "Wikidata\n(SPARQL endpoint)")
    process(ax, 5.0, 5.4, 3.6, 1.6, "1. Fetch external data", "fetch_external.py")
    store(ax, 9.6, 10.0, 3.8, 1.4, "data/*.jsonl", "train, dev, test: 11,000 cases")
    store(ax, 9.6, 5.5, 3.8, 1.4, "data/external/*.csv", "m49.csv, wikidata_states.csv")
    arrow(ax, (3.8, 10.7), (9.6, 10.7), "manual download (JSONL)")
    arrow(ax, (3.8, 7.2), (5.0, 6.6), "HTML table", offset=(0.1, 0.25))
    arrow(ax, (3.8, 5.2), (5.0, 5.8), "SPARQL JSON", offset=(0.1, -0.25))
    arrow(ax, (8.6, 6.2), (9.6, 6.2), "CSV", offset=(0, 0.2))

    # Preparation
    process(ax, 14.6, 7.9, 3.8, 1.8, "2. Clean, merge, link", "prepare.py")
    arrow(ax, (13.4, 10.5), (15.6, 9.7), "JSON", offset=(0.2, 0.2))
    arrow(ax, (13.4, 6.4), (15.6, 7.9), "CSV", offset=(0.25, -0.15))
    store(ax, 19.6, 7.9, 4.6, 1.8, "data/processed/*.jsonl", "cases (11,000) + paragraphs (262,580)")
    arrow(ax, (18.4, 8.8), (19.6, 8.8), "JSONL", offset=(0, 0.22))

    # Exploration
    process(ax, 14.6, 10.4, 3.8, 1.6, "3. Explore, characterize", "01_data_exploration.ipynb")
    arrow(ax, (13.4, 11.0), (14.6, 11.0), "pandas")
    store(ax, 19.6, 10.4, 4.6, 1.6, "report/figures, report/tables", "PDF/PNG charts, LaTeX tables")
    arrow(ax, (18.4, 11.2), (19.6, 11.2), "PDF, .tex", offset=(0, 0.22))

    # Indexing and retrieval
    store(ax, 9.6, 3.0, 3.8, 1.4, "solr/schema_*.json", "field types and analyzers")
    process(ax, 14.6, 2.9, 3.8, 1.8, "5. Index", "index.py")
    arrow(ax, (19.9, 7.9), (16.2, 4.7), "JSON batches", offset=(-1.0, 0.1))
    process(ax, 20.8, 5.5, 3.6, 1.4, "4. Encode paragraphs", "embed.py")
    arrow(ax, (22.6, 7.9), (22.6, 6.9), "text", offset=(0.5, 0))
    arrow(ax, (20.8, 5.9), (17.6, 4.7), "vectors (.npy)", offset=(0.6, -0.3))
    arrow(ax, (13.4, 3.7), (14.6, 3.7), "JSON")
    store(ax, 19.6, 2.9, 4.6, 1.8, "Solr 10 (Docker)", "cores: cases, paragraphs")
    arrow(ax, (18.4, 3.8), (19.6, 3.8), "HTTP", offset=(0, 0.22))

    process(ax, 14.6, 0.2, 3.8, 1.8, "6. Search", "search.py, semantic.py")
    entity(ax, 9.6, 0.4, 3.8, 1.4, "User\n(lawyer, researcher, NGO)")
    arrow(ax, (13.4, 1.4), (14.6, 1.4), "query", offset=(0, 0.2))
    arrow(ax, (14.6, 0.8), (13.4, 0.8), "ranked cases", offset=(0, -0.22))
    arrow(ax, (19.6, 3.3), (18.4, 1.4), "/select JSON", offset=(0.55, 0.15))
    store(ax, 19.6, 0.2, 4.6, 1.8, "eval/needs.json", "12 information needs")
    arrow(ax, (19.6, 1.1), (18.4, 1.1), "queries", offset=(0, -0.22))

    # Legend
    for i, (kind, text) in enumerate([("entity", "External entity"), ("process", "Process"), ("store", "Data store")]):
        ax.add_patch(Rectangle((24.6, 11.0 - i * 0.8), 0.5, 0.45, facecolor=COLORS[kind], edgecolor=INK, lw=0.8))
        ax.text(25.25, 11.22 - i * 0.8, text, va="center", fontsize=6.5)
    save(fig, "pipeline_dfd")


# ---------------------------------------------------------------- UML class diagram

def uml_class(ax, x, y, w, name, attributes):
    """Class box: name compartment + attribute compartment. Returns the box (x, y, w, h)."""
    line = 0.42
    h_name, h_attr = 0.6, line * len(attributes) + 0.25
    ax.add_patch(Rectangle((x, y + h_attr), w, h_name, facecolor="#e8e8e8", edgecolor=INK, lw=1))
    ax.add_patch(Rectangle((x, y), w, h_attr, facecolor=COLORS["class"], edgecolor=INK, lw=1))
    ax.text(x + w / 2, y + h_attr + h_name / 2, name, ha="center", va="center", fontsize=8.5, weight="bold")
    for i, attr in enumerate(attributes):
        ax.text(x + 0.15, y + h_attr - 0.3 - i * line, attr, ha="left", va="center", fontsize=6.8,
                family="monospace")
    return x, y, w, h_attr + h_name


def association(ax, p1, p2, label, m1, m2, diamond=False):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=INK, lw=0.9)
    if diamond:  # composition: filled diamond at the whole (p1)
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        n = (dx ** 2 + dy ** 2) ** 0.5
        ux, uy = dx / n * 0.28, dy / n * 0.28
        px, py = -uy * 0.55, ux * 0.55
        ax.add_patch(plt.Polygon([p1, (p1[0] + ux + px, p1[1] + uy + py), (p1[0] + 2 * ux, p1[1] + 2 * uy),
                                  (p1[0] + ux - px, p1[1] + uy - py)], color=INK))
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ax.text(mx, my + 0.22, label, ha="center", va="center", fontsize=6.8, style="italic",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.5))

    def near(a, b, t=0.16):
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    for point, text in ((near(p1, p2), m1), (near(p2, p1), m2)):
        ax.text(point[0] + 0.12, point[1] - 0.22, text, fontsize=6.8, color="#333333")


def draw_uml():
    fig, ax = plt.subplots(figsize=(11, 6.6))
    ax.set_xlim(0, 22)
    ax.set_ylim(0, 13)
    ax.axis("off")

    uml_class(ax, 7.6, 6.2, 5.4, "Case", ["id: string  (HUDOC id)", "caseNo: string", "title: string",
                                          "judgmentDate: date", "outcome: {violation, no violation}",
                                          "split: {train, dev, test}"])
    uml_class(ax, 7.6, 0.3, 5.4, "FactParagraph", ["position: int", "number: int  (in the judgment)", "text: string",
                                                   "isRationale: boolean"])
    uml_class(ax, 16.0, 6.9, 5.4, "Article", ["code: string  (e.g. 6, P1-1)", "name: string",
                                              "protocol: int [0..1]"])
    uml_class(ax, 0.3, 6.9, 5.0, "RespondentState", ["name: string  (as in ECtHR)", "iso3: string",
                                                     "wikidataQid: string"])
    uml_class(ax, 0.3, 2.3, 5.0, "M49SubRegion", ["name: string", "region: string"])
    uml_class(ax, 0.3, 10.9, 5.0, "Applicant", ["name: string"])

    association(ax, (10.3, 6.2), (10.3, 2.75), "facts", "1", "1..*", diamond=True)
    association(ax, (13.0, 8.9), (16.0, 8.9), "alleges", "*", "*")
    association(ax, (13.0, 7.3), (16.0, 7.3), "violates", "*", "*")
    association(ax, (7.6, 7.9), (5.3, 7.9), "respondent", "*", "1..*")
    association(ax, (2.8, 6.9), (2.8, 3.99), "belongs to", "*", "1")
    association(ax, (8.6, 9.57), (5.3, 11.45), "lodged by", "*", "0..*")
    association(ax, (13.0, 1.6), (18.7, 6.9), "cited in assessment of", "*", "*")
    ax.text(15.6, 0.4, "Sources: ECtHR-NAACL2021 (Case, FactParagraph, Applicant, Article codes);\n"
                       "ECHR text (Article names); UN M49 and Wikidata (RespondentState, M49SubRegion).",
            fontsize=6.3, color="#555555")
    save(fig, "domain_uml")


if __name__ == "__main__":
    draw_dfd()
    draw_uml()
