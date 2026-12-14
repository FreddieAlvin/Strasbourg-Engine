"""Build docs/Strasbourg_Engine_Final.pptx (python-pptx, native charts, speaker notes).

The results and the choice of S4 come from app/results.json (src/export_results.py, run by `make final`); while
that file is provisional or missing, those slides show "pending".
Needs: pip install python-pptx. Usage: python docs/build_final_deck.py
"""
import json
import sys

from deck_kit import *   # noqa: F401,F403  drawing helpers and the palette

sys.path.insert(0, str(ROOT / "src"))
from pool import read_runs   # noqa: E402
from sheets import EVALUATED   # noqa: E402

RESULTS_FILE = ROOT / "app" / "results.json"
RESULTS = json.loads(RESULTS_FILE.read_text(encoding="utf-8")) if RESULTS_FILE.exists() else None
FINAL = RESULTS is not None and not RESULTS["provisional"]
POOL = read_runs(10)
POOL_SIZE = sum(len(v) for v in POOL.values())
MEMBERS = ["Pedro Peras", "Alexandre Furriel", "Rui Peixoto", "Ekaterina Mesh"]


def mean(group, setup, measure="nDCG@10"):
    return RESULTS["means"][group][setup][measure]

OUT = ROOT / "docs" / "Strasbourg_Engine_Final.pptx"
LIGHT = RGBColor(0xD6, 0xDC, 0xE6)
LIGHT_BLUE = RGBColor(0x6F, 0x8F, 0xC2)


def notes(slide, content):
    slide.notes_slide.notes_text_frame.text = content


def arrow(slide, x, y, w=0.3, h=0.3, down=False, fill=STEEL):
    shape(slide, MSO_SHAPE.DOWN_ARROW if down else MSO_SHAPE.RIGHT_ARROW, x, y, w, h, fill)


def box(slide, x, y, w, h, head, sub="", fill=PANEL, ink=NAVY, size=15):
    card(slide, x, y, w, h, fill=fill, name=head)
    text(slide, x + 0.15, y + 0.12, w - 0.3, 0.35, head, size=size, color=ink, bold=True, align=PP_ALIGN.CENTER)
    if sub:
        text(slide, x + 0.15, y + 0.5, w - 0.3, h - 0.55, sub, size=12, color=ink if fill == NAVY else INK,
             align=PP_ALIGN.CENTER)


def table(slide, x, y, widths, rows, row_h=0.42, size=14):
    """First row = header."""
    for i, row in enumerate(rows):
        top = y + i * row_h
        shape(slide, MSO_SHAPE.RECTANGLE, x, top, sum(widths), row_h - 0.04, NAVY if i == 0 else PANEL)
        cx = x
        for width, value in zip(widths, row):
            opts = {"color": WHITE if i == 0 else INK, "bold": i == 0}
            if isinstance(value, tuple):
                value, extra = value
                opts.update(extra)
            text(slide, cx + 0.12, top, width - 0.2, row_h - 0.04, [[(value, opts)]], size=size,
                 anchor=MSO_ANCHOR.MIDDLE)
            cx += width


# ================================================================ 1. Title
s = new_slide(dark=True)
badge(s, 0.6, 1.2, "§", d=0.7, size=22)
text(s, 0.6, 2.2, 11.5, 1.0, "Strasbourg Engine", size=54, color=WHITE, font=HEAD, bold=True)
text(s, 0.6, 3.4, 11.5, 0.9, "Searching the facts of European Court of Human Rights judgments",
     size=24, color=LIGHT, font=HEAD, italic=True)
text(s, 0.6, 4.6, 11.5, 0.4, "Final search system  ·  PRI 2026/27  ·  M.IA", size=16, color=GOLD, bold=True)
text(s, 0.6, 5.1, 11.5, 0.8, "Lexical, semantic and hybrid search  ·  4 techniques  ·  12 information needs  ·  3 judges per case",
     size=16, color=STEEL)
text(s, 0.6, 6.2, 11.5, 0.4, "  ·  ".join(MEMBERS), size=15, color=WHITE)
notes(s, "One sentence: since the checkpoint we added semantic and hybrid search, tested four techniques on the hybrid, "
         "judged every top-10 case with three judges, and chose a final setup with a rule fixed in advance.")

# ================================================================ 2. Context
s = new_slide()
title(s, "Finding earlier cases with the same facts", "Context")
bullets(s, 0.6, 1.75, 6.3, 4.6, [
    [("Task: ", {"bold": True}), ("11,000 judgments of the European Court of Human Rights; find those whose ", {}),
     ("facts", {"bold": True}), (" match a situation.", {})],
    [("Users: ", {"bold": True}), ("lawyers, researchers, NGOs.", {})],
    [("Two difficulties: ", {"bold": True}),
     ("users' words differ from the words in the facts, and many cases mention a topic only as background.", {})],
    [("At the checkpoint: ", {"bold": True}),
     ("better text analysis (S1) improved every measure over the baseline (S0), but solves neither.", {})],
], size=17, spacing=14)
card(s, 7.4, 1.75, 5.3, 2.0, name="User words")
text(s, 7.7, 1.95, 4.8, 0.3, "WHAT THE USER TYPES", size=12, color=GOLD, bold=True)
text(s, 7.7, 2.35, 4.8, 1.3, "“police beat him until he signed”", size=20, color=NAVY, font=HEAD, italic=True)
arrow(s, 9.85, 3.98, 0.45, 0.5, down=True, fill=GOLD)
card(s, 7.4, 4.7, 5.3, 2.0, name="Facts")
text(s, 7.7, 4.9, 4.8, 0.3, "WHAT HYBRID SEARCH FINDS FIRST", size=12, color=GOLD, bold=True)
text(s, 7.7, 5.28, 4.8, 0.95, "“…the policemen beat him to make him sign a confession…”", size=16, color=INK, italic=True)
text(s, 7.7, 6.25, 4.8, 0.3, "Samoylov v. Russia (2008), rank 1 in S3", size=12, color=MUTED)
footer(s, 2)
notes(s, "The example is a real query, not one of the 12 information needs. It shows what the system does; it is not "
         "evidence of quality.")

# ================================================================ 3. What changed
s = new_slide()
title(s, "What changed since the checkpoint", "Overview")
rows = [("", "Checkpoint", "Final system"),
        ("Search types", "lexical", "lexical, semantic, hybrid"),
        ("Setups compared", "S0 and S1", "S1 lexical, S2 semantic, S3 hybrid, S3.1–S3.4, S4"),
        ("Information needs", "7 (IN1–IN7)", "12 (IN8–IN12 are new)"),
        ("Judges per case", "1", "3 of 4; final grade = median"),
        ("Cases to judge", "94 (S0 + S1)", f"{POOL_SIZE}"),
        ("Agreement", "not measured", f"Fleiss kappa {RESULTS['agreement']['fleiss']:.2f}" if FINAL
         else "Fleiss and Cohen kappa")]
table(s, 0.6, 1.85, [2.9, 3.2, 6.0], [tuple((c, {"bold": True, "color": NAVY}) if i and not j else c
                                            for j, c in enumerate(r)) for i, r in enumerate(rows)], row_h=0.6, size=16)
text(s, 0.6, 6.3, 12.1, 0.4, "The collection, the documents and the ranking of S0 and S1 did not change.", size=14, color=MUTED)
footer(s, 3)
notes(s, "Collection: 11,000 cases, 262,580 paragraphs, linked to UN M49 and Wikidata. S0 and S1 give exactly the same "
         "rankings as at the checkpoint.")

# ================================================================ 4. Questions
s = new_slide()
title(s, "Four experimental questions", "Design")
qs = [("Does semantic search find relevant cases that lexical search misses?", "S2 vs S1"),
      ("Does a hybrid improve on both?", "S3 vs S1, S2"),
      ("Which techniques improve the hybrid?", "S3.1–S3.4 vs S3"),
      ("Is S4, keeping only those, better on needs not used to choose it?", "IN8–IN12")]
for i, (q, how) in enumerate(qs):
    y = 1.75 + i * 0.98
    card(s, 0.6, y, 12.1, 0.84, name=f"Q{i + 1}")
    badge(s, 0.8, y + 0.15, f"Q{i + 1}", d=0.54, size=13)
    text(s, 1.6, y, 8.4, 0.84, q, size=18, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 10.1, y, 2.4, 0.84, how, size=15, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.RIGHT)
footer(s, 4)
notes(s, "S1 is the best baseline of the checkpoint: every new setup is compared with it on the same queries and judgments.")

# ================================================================ 5. Needs
s = new_slide()
title(s, "Twelve needs: seven to choose, five to confirm", "Information needs")
card(s, 0.6, 1.75, 5.6, 4.6, name="Choose")
text(s, 0.95, 1.95, 4.9, 0.4, "IN1–IN7  ·  choose S4", size=18, color=NAVY, font=HEAD, bold=True)
bullets(s, 0.95, 2.55, 4.9, 2.9, ["Coerced confessions", "Journalists sanctioned for articles", "Restricted evidence or witnesses",
                                 "Bans on religious symbols", "Overcrowded prisons, Southern Europe", "Extradition to torture",
                                 "Civilian casualties of bombardment"], size=15, spacing=5)
text(s, 0.95, 5.55, 4.9, 0.6, "S1 already scores P@10 = 1 on four of them.", size=13, color=MUTED)
card(s, 6.6, 1.75, 6.1, 4.6, fill=NAVY, name="Confirm")
text(s, 6.95, 1.95, 5.4, 0.4, "IN8–IN12  ·  confirm S4", size=18, color=WHITE, font=HEAD, bold=True)
new = [("IN8", "police did not protect woman from violent husband"), ("IN9", "employee dismissed for exposing wrongdoing at work"),
       ("IN10", "families living next to a polluting factory"), ("IN11", "reporter attacked or killed because of their work"),
       ("IN12", "gay couple refused rights given to married couples")]
for i, (k, q) in enumerate(new):
    text(s, 6.95, 2.55 + i * 0.58, 0.8, 0.3, k, size=15, color=GOLD, bold=True)
    text(s, 7.75, 2.55 + i * 0.58, 4.8, 0.5, q, size=14, color=WHITE)
text(s, 6.95, 5.55, 5.5, 0.6, "Everyday words on purpose: this favours semantic search. IN12 is a control.", size=13, color=LIGHT)
text(s, 0.6, 6.5, 12.1, 0.35, "Each query was frozen before its judging and is the same for every run.", size=13, color=MUTED)
footer(s, 5)
notes(s, "Splitting the needs avoids scoring S4 on the same needs used to choose its parts. Limit: the two groups differ in "
         "vocabulary. IN12 is kept because dropping a need where the baseline does well would bias the comparison.")

# ================================================================ 6. Teacher feedback: lexical tests
s = new_slide()
title(s, "Query-side changes: none clearly beats S1", "Lexical tests")
cd = CategoryChartData()
cd.categories = ["S1", "S1a weights", "S1b proximity", "S1c min. match", "S1d BM25 b", "S1e combined"]
cd.add_series("P@10, unjudged cases not relevant", (0.886, 0.800, 0.671, 0.857, 0.843, 0.771))
cd.add_series("possible gain if all unjudged are relevant", (0, 0.014, 0.215, 0, 0.071, 0))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, Inches(0.6), Inches(1.65), Inches(7.6), Inches(5.1), cd)
ch = gf.chart
style_chart(ch)
color_series(ch, [NAVY, STEEL])
ch.value_axis.maximum_scale, ch.value_axis.minimum_scale, ch.value_axis.major_unit = 1.0, 0, 0.2
ch.value_axis.tick_labels.number_format = "0.0"
ch.value_axis.tick_labels.number_format_is_linked = False
ch.category_axis.tick_labels.font.size = Pt(11)
ch.plots[0].gap_width = 60
ch.plots[0].overlap = 100
p0 = ch.plots[0].series[0]
p0.data_labels.show_value = True
p0.data_labels.number_format = "0.00"
p0.data_labels.number_format_is_linked = False
p0.data_labels.position = XL_LABEL_POSITION.INSIDE_END
p0.data_labels.font.size = Pt(11)
p0.data_labels.font.color.rgb = WHITE
for i, (k, d) in enumerate([("Why", "S0 → S1 changed only text analysis; these change the query side, one at a time"),
                            ("Field weights", "lose on IN2 and IN3"),
                            ("Minimum match", "keeps only 11 cases on IN4"),
                            ("Whole-query phrase boost", "changed no ranking on IN1–IN7")]):
    y = 1.8 + i * 1.2
    badge(s, 8.6, y, str(i + 1), d=0.45, size=14)
    text(s, 9.2, y - 0.02, 3.5, 0.3, k, size=15, color=NAVY, bold=True)
    text(s, 9.2, y + 0.33, 3.5, 0.8, d, size=13)
text(s, 8.6, 6.45, 4.1, 0.4, "IN1–IN7, one judge; S1b and S1d are undecided", size=11, color=MUTED)
footer(s, 6)
notes(s, "P@10: S1a 0.800-0.814, S1b 0.671-0.886, S1c 0.857, S1d 0.843-0.914, S1e 0.771, S1 0.886. The interval counts the "
         "unjudged top-10 cases (1, 15, 5) as all not relevant or all relevant. These runs are not in the new judging pool.")

# ================================================================ 7. Semantic search
s = new_slide()
title(s, "Semantic search: the nearest paragraph decides", "S2")
steps = [("Paragraphs", "262,580 fact paragraphs, median 46 words"), ("Vectors", "bge-small-en-v1.5: 384 numbers each"),
         ("Solr", "vector field in the paragraphs core"), ("Query", "encoded with the same model"),
         ("Nearest", "3,000 nearest paragraphs (cosine)"), ("Case score", "its best paragraph")]
for i, (h, d) in enumerate(steps):
    x = 0.6 + (i % 3) * 4.15
    y = 1.8 + (i // 3) * 1.85
    card(s, x, y, 3.75, 1.5, fill=PANEL if i < 3 else NAVY, name=h)
    badge(s, x + 0.2, y + 0.2, str(i + 1), d=0.45, size=14)
    text(s, x + 0.8, y + 0.22, 2.8, 0.35, h, size=17, color=NAVY if i < 3 else WHITE, bold=True, font=HEAD)
    text(s, x + 0.8, y + 0.68, 2.8, 0.75, d, size=14, color=INK if i < 3 else LIGHT)
    if i % 3 < 2:
        arrow(s, x + 3.8, y + 0.6, 0.28, 0.3)
text(s, 0.6, 5.5, 1.0, 0.3, "Offline", size=12, color=MUTED, bold=True)
text(s, 1.5, 5.5, 4, 0.3, "steps 1–3 (light)", size=12, color=MUTED)
text(s, 4.75, 5.5, 1.2, 0.3, "Per query", size=12, color=MUTED, bold=True)
text(s, 5.85, 5.5, 4, 0.3, "steps 4–6 (dark)", size=12, color=MUTED)
bullets(s, 0.6, 5.95, 12.1, 0.9, [
    "Why paragraphs: the model reads 512 tokens; a median case has about 1,000 words, and 1% of paragraphs exceed 370.",
    "Check: the top 10 equals an exact search on IN1–IN7."], size=14, spacing=4)
footer(s, 7)
notes(s, "Filters (IN5: Southern Europe) are applied before the vector search. The 7 original needs were compared with a "
         "brute-force calculation over all paragraphs: identical top 10, 699 of 700 in the top 100.")

# ================================================================ 8. Hybrid
s = new_slide()
title(s, "Hybrid search: merge two very different rankings", "S3")
cd = CategoryChartData()
cd.categories = [f"IN{i}" for i in range(1, 13)]
cd.add_series("Cases shared by the top 10 of S1 and S2", (2, 0, 1, 5, 4, 7, 5, 1, 0, 3, 0, 7))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.65), Inches(7.6), Inches(5.0), cd)
ch = gf.chart
style_chart(ch, legend=False)
ch.has_title = True
ch.chart_title.text_frame.text = "Cases shared by the top 10 of S1 (lexical) and S2 (semantic)"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
color_series(ch, [NAVY])
ch.value_axis.maximum_scale, ch.value_axis.minimum_scale, ch.value_axis.major_unit = 10, 0, 2
pl = ch.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.size = Pt(11)
card(s, 8.6, 1.75, 4.1, 1.75, fill=NAVY, name="RRF")
text(s, 8.85, 1.92, 3.6, 0.35, "Reciprocal Rank Fusion", size=16, color=WHITE, bold=True, font=HEAD)
text(s, 8.85, 2.35, 3.6, 0.4, "score = Σ 1 / (60 + rank)", size=16, color=GOLD, font=MONO, bold=True)
text(s, 8.85, 2.85, 3.6, 0.55, "ranks only: BM25 and similarity are on different scales", size=13, color=LIGHT)
for i, (k, d) in enumerate([("2.9 of 10", "shared on average, 12 needs"),
                            ("0 of 10", "on IN2, IN9 and IN11"),
                            ("k = 60", "value of the original paper, not tuned")]):
    y = 3.85 + i * 0.92
    text(s, 8.6, y, 1.75, 0.4, k, size=20, color=NAVY, bold=True, font=HEAD)
    text(s, 10.35, y + 0.05, 2.4, 0.7, d, size=14)
text(s, 8.6, 6.55, 4.1, 0.3, "Different does not mean better: judging decides.", size=11, color=MUTED)
footer(s, 8)
notes(s, "S1 and S2 find different cases, so the hybrid can combine them. Whether the cases only one of them finds are "
         "relevant is what the judging answers (Q1, Q2).")

# ================================================================ 9. Techniques
s = new_slide()
title(s, "Four techniques, each added to the hybrid", "Experiments")
cards = [("S3.1", "S3 · lexical side", "Query reformulation", "8 alternative terms from an LLM, half weight",
          "“polluting” is in 5 of 11,000 cases"),
         ("S3.2", "S3 · semantic side", "Multi-paragraph scoring", "mean of a case's 3 nearest paragraphs",
          "one passing mention counts less"),
         ("S3.3", "S3 · semantic side", "Hypothetical documents", "query + 3 invented facts paragraphs from an LLM",
          "a legal concept becomes a narrative"),
         ("S3.4", "S3 · after fusion", "Cross-encoder", "re-orders the top 100, reading query and paragraph together",
          "finer order than separate vectors")]
for i, (name, base, head, what, why) in enumerate(cards):
    x = 0.6 + i * 3.1
    card(s, x, 1.75, 2.85, 4.2, fill=PANEL, name=name)
    text(s, x + 0.25, 1.95, 2.4, 0.4, name, size=19, color=NAVY, bold=True, font=HEAD)
    text(s, x + 0.25, 2.4, 2.4, 0.3, base, size=12, color=GOLD, bold=True)
    text(s, x + 0.25, 2.85, 2.4, 0.6, head, size=15, color=NAVY, bold=True)
    text(s, x + 0.25, 3.5, 2.4, 1.1, what, size=14)
    text(s, x + 0.25, 4.75, 2.4, 0.3, "WHY", size=11, color=MUTED, bold=True)
    text(s, x + 0.25, 5.02, 2.4, 0.85, why, size=13, color=INK, italic=True)
text(s, 0.6, 6.15, 12.1, 0.7, "Same parameters for every need, none tuned. The LLM (Gemini) saw only the query texts; its answers "
     "are stored unchanged.", size=13, color=MUTED)
footer(s, 9)
notes(s, "Reformulation was requested twice: the first answer broke a format rule (a four-word term) and was never run. "
         "All four are compared with the same base, S3. The semantic parts match an independent calculation on all 12 needs. Other ideas considered: "
         "pseudo-relevance feedback was dropped because the distinctive words of the top 10 are often names. Add the exact "
         "Gemini version and which member explored which technique.")

# ================================================================ 10. S4
s = new_slide()
title(s, "S4 keeps only what improves the hybrid", "Final setup")
box(s, 0.6, 2.2, 1.9, 1.3, "S3", "hybrid base", fill=PANEL)
for i, name in enumerate(["S3.1", "S3.2", "S3.3", "S3.4"]):
    box(s, 3.2, 1.7 + i * 0.62, 1.6, 0.52, name, "", fill=PANEL, size=13)
box(s, 5.6, 2.2, 3.6, 1.3, "Rule, fixed in advance", "keep a technique if its S3.x beats S3 on mean nDCG@10, IN1–IN7",
    fill=GOLD)
box(s, 10.0, 2.2, 2.7, 1.3, "S4", "S3 + kept techniques", fill=NAVY, ink=WHITE)
arrow(s, 2.65, 2.7, 0.4)
arrow(s, 4.95, 2.7, 0.5)
arrow(s, 9.35, 2.7, 0.5)
if FINAL:
    m, kept = RESULTS["s4"]["mean_ndcg10"], RESULTS["s4"]["techniques"]
    parts = {"S3.1": "reform", "S3.2": "multi", "S3.3": "hyde", "S3.4": "rerank"}
    text(s, 0.6, 4.4, 12.1, 0.35, f"Mean nDCG@10 on IN1–IN7 (S3 = {m['S3']:.3f})", size=15, color=NAVY, bold=True)
    for i, setup in enumerate(parts):
        x, ok = 0.6 + i * 3.1, parts[setup] in kept
        text(s, x, 4.85, 1.3, 0.5, f"{m[setup]:.3f}", size=24, color=GREEN if ok else MUTED, bold=True, font=HEAD)
        text(s, x + 1.35, 4.97, 1.7, 0.4, f"{setup} {'kept' if ok else 'left out'}", size=14)
    footnote = f"S4 = S3 + {', '.join(kept) or 'nothing'}. Its run is the already judged run of that combination."
else:
    text(s, 0.6, 4.6, 12.1, 0.6, "The choice is made by src/select_s4.py once every case has its final grade.",
         size=16, color=MUTED)
    footnote = "All 16 combinations of the four techniques were run and judged, so any S4 is already judged."
text(s, 0.6, 6.3, 12.1, 0.5, footnote, size=13, color=MUTED)
footer(s, 10)
notes(s, "The rule was written down before any result of S3.1-S3.4 was seen. IN8-IN12 are not used for the choice; "
         "they confirm S4 on the results slide.")

# ================================================================ 11. Evaluation protocol
s = new_slide()
title(s, "One pool, three independent judges per case", "Evaluation protocol")
steps = [(f"{len(EVALUATED)} runs", "S0–S4 and every combination of techniques; top 10 of each"),
         (f"{POOL_SIZE} cases", "over 12 needs; nothing shows which run found a case"),
         ("3 of 4 judges", f"0 / 1 / 2, against the narrative, with a reason; {3 * POOL_SIZE:,} grades"),
         ("Collective grade", "the median; kappa is measured before any discussion")]
for i, (h, d) in enumerate(steps):
    x = 0.6 + i * 3.1
    card(s, x, 1.85, 2.85, 2.6, name=h)
    badge(s, x + 0.3, 2.05, str(i + 1), d=0.55, size=17)
    text(s, x + 0.3, 2.75, 2.35, 0.4, h, size=18, color=NAVY, bold=True, font=HEAD)
    text(s, x + 0.3, 3.2, 2.35, 1.2, d, size=14)
    if i < 3:
        arrow(s, x + 2.88, 3.0, 0.2, 0.3)
counts = [(f"IN{i}", len(POOL[f"IN{i}"])) for i in range(1, 13)]
text(s, 0.6, 4.75, 12, 0.35, "Cases to judge per need", size=14, color=NAVY, bold=True)
for i, (n, c) in enumerate(counts):
    x = 0.6 + i * 1.02
    text(s, x, 5.15, 0.95, 0.3, n, size=12, color=MUTED, bold=True)
    text(s, x, 5.42, 0.95, 0.4, str(c), size=18, color=NAVY, bold=True, font=HEAD)
bullets(s, 0.6, 6.0, 12.1, 0.9, [
    "Grades 1 and 2 count as relevant; nDCG@10 uses the grades. Runs are cut at rank 10, so every scored case is judged.",
    "Recall, MAP@10 and P-R curves are relative to the pool."], size=14, spacing=4)
footer(s, 11)
notes(s, "Each pair of judges shares 224-225 cases. The first judge's 121 checkpoint grades are kept; 102 of them are in "
         "the new pool. Judges may not open each other's sheets or the rankings.")

# ================================================================ 12. Results
s = new_slide()
title(s, "Results" if FINAL else "Results: being judged", "Results")
P = ("pending", {"color": MUTED, "italic": True})
rows = [("Setup", "P@10 · 1–7", "nDCG · 1–7", "P@10 · 8–12", "nDCG · 8–12")]
for setup in ["S0", "S1", "S2", "S3", "S3.1", "S3.2", "S3.3", "S3.4", "S4"]:
    name = f"{setup}  " + next((x["name"] for x in RESULTS["setups"] if x["id"] == setup), "") if RESULTS else setup
    if FINAL:
        c, f = RESULTS["means"]["choose"][setup], RESULTS["means"]["confirm"][setup]
        rows.append((name, f"{c['P@10']:.2f}", f"{c['nDCG@10']:.2f}", f"{f['P@10']:.2f}", f"{f['nDCG@10']:.2f}"))
    else:
        rows.append((name, P, P, P, P))
table(s, 0.6, 1.75, [4.5, 1.9, 1.9, 1.9, 1.9], rows, row_h=0.46, size=14)
text(s, 0.6, 6.45, 12.1, 0.4, "Top 10 of each setup; pool = top 10 of the setups shown; three judges per case, median grade. "
     "IN1–IN7 chose S4, IN8–IN12 confirm it.", size=13, color=MUTED)
footer(s, 12)
notes(s, "Read the table by columns: on IN1-IN7 almost every setup is above 0.9, because four of those needs are saturated; "
         "the differences are on IN8-IN12, the everyday-language needs. MAP@10, MRR, P@5 and the P-R curves are in the report "
         "and in the interface. nDCG uses the grades as gains, so a case graded 2 counts twice as much as a 1.")
if FINAL:
    # ============================================================ 13. Findings
    s = new_slide()
    title(s, "Answers to the four questions", "Findings")
    per = RESULTS["metrics"]
    q = [("Q1", "Semantic finds what lexical misses",
          f"Only on everyday wording: on IN8–IN12 S2 {mean('confirm', 'S2'):.2f} vs S1 {mean('confirm', 'S1'):.2f} nDCG@10 "
          f"(IN11: {per['S1']['IN11']['nDCG@10']:.2f} → {per['S2']['IN11']['nDCG@10']:.2f}); on IN1–IN7 it is worse, "
          f"{mean('choose', 'S2'):.2f} vs {mean('choose', 'S1'):.2f}."),
         ("Q2", "The hybrid is the robust choice",
          f"Never far from the best base: IN1–IN7 {mean('choose', 'S3'):.2f} (S1 {mean('choose', 'S1'):.2f}); "
          f"IN8–IN12 {mean('confirm', 'S3'):.2f}, above S1 and S2. The two lists share 2.9 of 10 cases."),
         ("Q3", "The best technique depends on the needs",
          f"IN1–IN7: multi-paragraph best, HyDE worst. IN8–IN12: HyDE best ({mean('confirm', 'S3.3'):.2f}). "
          f"Only query reformulation beats S3 on both groups ({mean('choose', 'S3.1'):.2f} / {mean('confirm', 'S3.1'):.2f})."),
         ("Q4", "S4 does not confirm",
          f"On IN8–IN12 S4 scores {mean('confirm', 'S4'):.2f}: better than S1 ({mean('confirm', 'S1'):.2f}) but below "
          f"S3 ({mean('confirm', 'S3'):.2f}). The cross-encoder is the cause (next slides).")]
    for i, (k, head, body) in enumerate(q):
        x, y = 0.6 + (i % 2) * 6.15, 1.75 + (i // 2) * 2.55
        card(s, x, y, 5.95, 2.35, name=k)
        badge(s, x + 0.25, y + 0.25, k, d=0.62, size=15)
        text(s, x + 1.05, y + 0.25, 4.7, 0.6, head, size=18, color=NAVY, bold=True, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.3, y + 1.0, 5.4, 1.3, body, size=14)
    footer(s, 13)
    notes(s, "Q1: semantic search wins where the query words are not the words of the facts (IN9, IN11), and loses where "
             "the legal term itself appears in the facts (IN2, IN4). Q2: the hybrid keeps the good cases of both lists. Q3: "
             "the ranking of the techniques on IN1-IN7 is not the ranking on IN8-IN12; the differences on IN1-IN7 are small "
             "because four needs are saturated. Q4: honest negative result; the rule was fixed before the results, so we "
             "report it as it came out.")

    # ============================================================ 14. Per need
    s = new_slide()
    title(s, "Per need: the gains are on everyday wording", "Results per need")
    needs = [f"IN{i}" for i in range(1, 13)]
    cd = CategoryChartData()
    cd.categories = needs
    for setup in ["S1", "S2", "S3", "S4"]:
        cd.add_series(f"{setup} {next(x['name'] for x in RESULTS['setups'] if x['id'] == setup)}",
                      [per[setup][n]["nDCG@10"] for n in needs])
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.6), Inches(8.6), Inches(5.2),
                            cd).chart
    style_chart(ch)
    color_series(ch, [STEEL, LIGHT_BLUE, NAVY, GOLD])
    ch.value_axis.maximum_scale, ch.value_axis.minimum_scale, ch.value_axis.major_unit = 1.0, 0, 0.25
    ch.value_axis.tick_labels.number_format = "0.00"
    ch.value_axis.tick_labels.number_format_is_linked = False
    ch.plots[0].gap_width = 70
    for i, (k, d) in enumerate([("IN1–IN7", "saturated: IN1, IN5, IN6 at 1.0 for all"),
                                ("IN9, IN11", "lexical near 0; semantic search finds relevant cases"),
                                ("IN2, IN4", "semantic weakest: the facts use the query's legal words (defamation, headscarf)"),
                                ("IN9, IN10, IN12", "S4 falls below S3: the cross-encoder reorders a good list")]):
        y = 1.8 + i * 1.22
        badge(s, 9.6, y, str(i + 1), d=0.45, size=14)
        text(s, 10.2, y - 0.02, 2.6, 0.3, k, size=15, color=NAVY, bold=True)
        text(s, 10.2, y + 0.32, 2.6, 0.9, d, size=12)
    footer(s, 14)
    notes(s, "nDCG@10 per need; S1 lexical, S2 semantic, S3 hybrid, S4 final. Values are in the report table "
             "final_per_need and in the interface, where every case and every judge's reason can be opened.")

    # ============================================================ 15. Ablation
    s = new_slide()
    title(s, "Ablation: the cross-encoder hurts in combination", "Ablation")
    ab = RESULTS["ablation"]
    cd = CategoryChartData()
    cd.categories = [a["variant"].replace("without", "S4 without") if a["variant"] != "S4" else "S4"
                     for a in ab]
    cd.add_series("IN1–IN7 (choose)", [a["choose"]["nDCG@10"] for a in ab])
    cd.add_series("IN8–IN12 (confirm)", [a["confirm"]["nDCG@10"] for a in ab])
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.6), Inches(7.6), Inches(5.2),
                            cd).chart
    style_chart(ch)
    color_series(ch, [NAVY, GOLD])
    ch.value_axis.maximum_scale, ch.value_axis.minimum_scale, ch.value_axis.major_unit = 1.0, 0, 0.25
    ch.value_axis.tick_labels.number_format = "0.00"
    ch.value_axis.tick_labels.number_format_is_linked = False
    ch.plots[0].gap_width = 80
    for series in ch.plots[0].series:
        series.data_labels.show_value = True
        series.data_labels.number_format = "0.00"
        series.data_labels.number_format_is_linked = False
        series.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        series.data_labels.font.size = Pt(11)
    best = ab[-1]
    card(s, 8.6, 1.75, 4.1, 2.3, name="Without rerank")
    text(s, 8.9, 1.95, 3.6, 0.3, "S4 WITHOUT RE-RANKING", size=12, color=GOLD, bold=True)
    text(s, 8.9, 2.3, 3.6, 0.8, f"{best['confirm']['nDCG@10']:.2f}", size=40, color=NAVY, bold=True, font=HEAD)
    text(s, 8.9, 3.25, 3.6, 0.7, f"nDCG@10 on IN8–IN12, against {ab[0]['confirm']['nDCG@10']:.2f} for S4", size=13)
    bullets(s, 8.6, 4.3, 4.1, 2.5, [
        "Alone, the cross-encoder gained only +0.005 on IN1–IN7: within noise, yet kept by the rule",
        "It was trained on web questions (MS MARCO), not on legal facts",
        "Not adopted after the fact: that would choose on the confirm needs"], size=13, spacing=6)
    footer(s, 15)
    notes(s, "Every combination of techniques was run and judged, so removing one technique from S4 is a real, judged run. "
             "Removing reformulation or multi-paragraph changes almost nothing; removing the re-ranker raises nDCG@10 on both "
             "groups. We do not switch S4 to that run, because we saw the confirm needs: it is a finding and a recommendation "
             "for future work, not a result. (Numbers here use the pool of the four ablation runs, so S4 differs slightly "
             "from the results table.)")

    # ============================================================ 16. Agreement
    s = new_slide()
    title(s, "The judges agree: Fleiss kappa " + f"{RESULTS['agreement']['fleiss']:.2f}", "Agreement")
    pairs = RESULTS["agreement"]["pairs"]
    cd = CategoryChartData()
    cd.categories = list(pairs)
    cd.add_series("Cohen kappa, relevant / not", [v["kappa"] for v in pairs.values()])
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.6), Inches(7.0), Inches(4.6),
                            cd).chart
    style_chart(ch, legend=False)
    color_series(ch, [NAVY])
    ch.value_axis.maximum_scale, ch.value_axis.minimum_scale, ch.value_axis.major_unit = 1.0, 0, 0.2
    ch.value_axis.tick_labels.number_format = "0.0"
    ch.value_axis.tick_labels.number_format_is_linked = False
    sr = ch.plots[0].series[0]
    sr.data_labels.show_value = True
    sr.data_labels.number_format = "0.00"
    sr.data_labels.number_format_is_linked = False
    sr.data_labels.position = XL_LABEL_POSITION.INSIDE_END
    sr.data_labels.font.color.rgb = WHITE
    sr.data_labels.font.size = Pt(12)
    text(s, 0.6, 6.3, 7.0, 0.4, f"{RESULTS['agreement']['cases_with_3']} cases with three grades; kappa on relevant "
         "(1 or 2) vs not (0), measured before any discussion", size=12, color=MUTED)
    for i, (k, d) in enumerate([("0.80–0.90 for every pair", "substantial to almost perfect on the Landis and Koch scale"),
                                ("Low per-need kappa ≠ disagreement", "IN5: 96% same label but kappa ≈ 0, because "
                                 "almost every case is relevant (kappa paradox)"),
                                ("Median grade", "a single disagreeing judge never decides a case")]):
        y = 1.8 + i * 1.5
        badge(s, 8.1, y, str(i + 1), d=0.45, size=14)
        text(s, 8.7, y - 0.02, 4.0, 0.3, k, size=15, color=NAVY, bold=True)
        text(s, 8.7, y + 0.33, 4.0, 1.1, d, size=13)
    footer(s, 16)
    notes(s, "Fleiss kappa over all cases with three grades; Cohen kappa per pair. Grades are reduced to relevant/not "
             "because the evaluation counts 1 and 2 as relevant. Cases whose grades were drafted for a teammate by an AI "
             "assistant are marked [AI draft] and excluded, because they would repeat the same judgment.")

    # ============================================================ 17. Interface
    s = new_slide()
    title(s, "The interface: every number can be opened", "Demo")
    shot = ROOT / "docs" / "interface.png"
    if shot.exists():
        s.shapes.add_picture(str(shot), Inches(0.6), Inches(1.6), width=Inches(7.9))
    else:
        card(s, 0.6, 1.75, 7.9, 4.9, fill=NAVY, name="Demo script")
        text(s, 0.95, 1.95, 7.2, 0.35, "DEMO SCRIPT  ·  2 MINUTES", size=12, color=GOLD, bold=True)
        bullets(s, 0.95, 2.45, 7.2, 4.1, [
            "Overview: the nine setups on IN1–IN7 and IN8–IN12, and the rule that chose S4",
            "Information needs → IN11: S1, S2 and S4 side by side; S1 finds no relevant case, S4 finds six",
            "Open a case: the three judges' grades and reasons, the snippet, the HUDOC link",
            "Search: “police beat him until he signed” with S3; rank 1 is a coerced confession",
        ], size=15, color=WHITE, spacing=12)
    for i, (k, d) in enumerate([("Overview", "the setups, mean measures per group of needs, P-R curves, the choice of S4"),
                                ("Information needs", "top 10 of any setups side by side; each case with its grade, "
                                 "every judge's reason, the snippet and a HUDOC link"),
                                ("Search", "any text, any setup, live in Solr")]):
        y = 1.75 + i * 1.6
        badge(s, 8.9, y, str(i + 1), d=0.45, size=14)
        text(s, 9.5, y - 0.02, 3.3, 0.3, k, size=15, color=NAVY, bold=True)
        text(s, 9.5, y + 0.33, 3.3, 1.2, d, size=13)
    text(s, 8.9, 6.4, 3.9, 0.4, "make app  →  http://localhost:8765", size=12, color=MUTED, font=MONO)
    footer(s, 17)
    notes(s, "Live demo if time allows (Solr must be running): open IN11 with S1 and S2 side by side, then type a free query "
             "such as 'police beat him until he signed' with S3. Otherwise point to the video.")

# ================================================================ Limitations
N_LIMITS = 13 + (5 if FINAL else 0)
s = new_slide()
title(s, "Limitations to keep in mind", "Discussion")
items = [("New needs favour semantic search", "IN8–IN12 use everyday words on purpose"),
         ("Two design choices saw rankings", "S2-multi was motivated by one wrong result; the LLM prompts were worded after seeing rankings"),
         ("One judge is not fully blind", "the first judge's sheets list the new cases at the end"),
         ("The pool is the limit", "recall, MAP and curves count only judged cases"),
         ("S4 is chosen on few needs", "seven to choose, five to confirm; no significance test")]
for i, (k, d) in enumerate(items):
    y = 1.75 + i * 0.98
    card(s, 0.6, y, 12.1, 0.84, name=k)
    badge(s, 0.8, y + 0.15, "!", d=0.54, size=16)
    text(s, 1.6, y, 4.4, 0.84, k, size=16, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 6.1, y, 6.4, 0.84, d, size=15, anchor=MSO_ANCHOR.MIDDLE)
footer(s, N_LIMITS)
notes(s, "State these before being asked. The split of the needs reduces, but does not remove, the risk of choosing S4 on the "
         "data that scores it.")

# ================================================================ Conclusions
if FINAL:
    s = new_slide(dark=True)
    text(s, 0.6, 0.62, 12, 0.8, "Conclusions", size=34, color=WHITE, font=HEAD, bold=True)
    text(s, 0.6, 1.6, 5.8, 0.4, "WHAT WE LEARNED", size=13, color=GOLD, bold=True)
    bullets(s, 0.6, 2.05, 5.9, 4.6, [
        f"Lexical and semantic search find different cases; their hybrid is the most robust setup "
        f"(nDCG@10 {mean('choose', 'S3'):.2f} / {mean('confirm', 'S3'):.2f})",
        "Query reformulation is the only technique that helps on both groups of needs",
        "Choosing techniques one by one on seven needs did not transfer: the re-ranker hurts in combination",
    ], size=16, color=LIGHT, spacing=14)
    text(s, 7.0, 1.6, 5.6, 0.4, "NEXT", size=13, color=GOLD, bold=True)
    bullets(s, 7.0, 2.05, 5.6, 4.6, [
        f"Test S3 + reformulation + multi-paragraph (no re-ranker, {RESULTS['ablation'][-1]['confirm']['nDCG@10']:.2f} on "
        "IN8–IN12) on new needs",
        "A legal-domain re-ranker instead of a web-trained one",
        "More needs and a significance test before choosing",
    ], size=16, color=LIGHT, spacing=14)
    footer(s, N_LIMITS + 1, dark=True)
    notes(s, "Close with the main message: hybrid search plus query reformulation is what we would deploy; the automatic "
             "selection rule was honest but too fragile with seven needs. Then questions.")
else:
    s = new_slide(dark=True)
    text(s, 0.6, 0.62, 12, 0.8, "Status and next steps", size=34, color=WHITE, font=HEAD, bold=True)
    bullets(s, 0.6, 2.05, 11, 4.4, ["Finish the judging, then run make final"], size=16, color=LIGHT)
    footer(s, N_LIMITS + 1, dark=True)

prs.save(OUT)
print(f"Wrote {OUT.relative_to(ROOT)} ({len(prs.slides)} slides)")
