"""Build docs/Strasbourg_Engine_Final.pptx (python-pptx, native charts, speaker notes).

DRAFT: the results slide is a placeholder until the 13 runs are judged (python src/qrels.py, python src/evaluate.py).
Needs: pip install python-pptx. Usage: python docs/build_final_deck.py
"""
from deck_kit import *   # noqa: F401,F403  drawing helpers and the palette

OUT = ROOT / "docs" / "Strasbourg_Engine_Final.pptx"
LIGHT = RGBColor(0xD6, 0xDC, 0xE6)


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
notes(s, "Group members: add names here or on this slide. One sentence: since the checkpoint we added semantic and hybrid "
         "search, tested four techniques, and are judging everything together with three judges per case.")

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
        ("Setups compared", "S0 and S1", "13 runs: 4 base, 4 techniques, 5 candidates for S4"),
        ("Information needs", "7 (IN1–IN7)", "12 (IN8–IN12 are new)"),
        ("Judges per case", "1", "3 of 4; final grade = median"),
        ("Cases to judge", "94 (S0 + S1)", "449"),
        ("Agreement", "not measured", "Fleiss and Cohen kappa")]
table(s, 0.6, 1.85, [2.9, 3.2, 6.0], [tuple((c, {"bold": True, "color": NAVY}) if i and not j else c
                                            for j, c in enumerate(r)) for i, r in enumerate(rows)], row_h=0.6, size=16)
text(s, 0.6, 6.3, 12.1, 0.4, "The collection, the documents and the ranking of S0 and S1 did not change.", size=14, color=MUTED)
footer(s, 3)
notes(s, "Collection: 11,000 cases, 262,580 paragraphs, linked to UN M49 and Wikidata. S0 and S1 give exactly the same "
         "rankings as at the checkpoint.")

# ================================================================ 4. Questions
s = new_slide()
title(s, "Five experimental questions", "Design")
qs = [("Does semantic search find relevant cases that lexical search misses?", "S2 vs S1"),
      ("Does a hybrid improve on both?", "S3 vs S1, S2"),
      ("Does each technique improve the setup it is applied to?", "4 comparisons"),
      ("Does it still help when all are combined?", "ablation of S4"),
      ("Is the combined system better than S1 on needs not used to choose it?", "IN8–IN12")]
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
title(s, "Four techniques, each on the setup it fits", "Experiments")
cards = [("S1-reform", "on S1 · lexical", "Query reformulation", "8 alternative terms from an LLM, half weight",
          "“polluting” is in 5 of 11,000 cases"),
         ("S2-multi", "on S2 · semantic", "Multi-paragraph scoring", "mean of a case's 3 best paragraphs",
          "one passing mention counts less"),
         ("S2-hyde", "on S2 · semantic", "Hypothetical documents", "query + 3 invented facts paragraphs from an LLM",
          "a legal concept becomes a narrative"),
         ("S3-rerank", "on S3 · hybrid", "Cross-encoder", "re-orders the top 100, reading query and paragraph together",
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
         "S2-multi, S2-hyde and S3-rerank match an independent calculation on all 12 needs. Other ideas considered: "
         "pseudo-relevance feedback was dropped because the distinctive words of the top 10 are often names. Add the exact "
         "Gemini version and which member explored which technique.")

# ================================================================ 10. S4
s = new_slide()
title(s, "S4 combines the techniques", "Final setup")
box(s, 0.6, 2.0, 1.5, 2.9, "Query", "", fill=PANEL)
box(s, 2.8, 2.0, 3.2, 1.2, "S1-reform", "lexical ranking, with alternative terms")
box(s, 2.8, 3.7, 3.2, 1.2, "S2 + HyDE + multi", "semantic ranking")
box(s, 6.7, 2.85, 2.1, 1.2, "RRF", "merge by rank", fill=GOLD)
box(s, 9.5, 2.85, 3.2, 1.2, "Cross-encoder", "re-orders the top 100", fill=NAVY, ink=WHITE)
arrow(s, 2.25, 2.45, 0.4)
arrow(s, 2.25, 4.15, 0.4)
arrow(s, 6.15, 2.95, 0.4)
arrow(s, 6.15, 3.65, 0.4)
arrow(s, 8.95, 3.3, 0.4)
text(s, 0.6, 5.2, 12.1, 0.35, "Ablation: top-10 cases of S4-all that stay when one technique is left out (mean of 12 needs)",
     size=15, color=NAVY, bold=True)
for i, (k, v) in enumerate([("no reformulation", "9.4"), ("no multi", "9.0"), ("no HyDE", "7.8"), ("no cross-encoder", "3.9")]):
    x = 0.6 + i * 3.1
    text(s, x, 5.6, 1.0, 0.5, v, size=26, color=NAVY if i < 3 else RED, bold=True, font=HEAD)
    text(s, x + 0.95, 5.72, 2.1, 0.4, k, size=14)
text(s, 0.6, 6.3, 12.1, 0.5, "The cross-encoder decides most of the final order. That measures change, not quality. "
     "S4 = the best of the five candidates on IN1–IN7.", size=13, color=MUTED)
footer(s, 10)
notes(s, "Five candidates: S4-all and four versions that leave out one technique. All are in the judging pool, so whichever "
         "wins is already judged.")

# ================================================================ 11. Evaluation protocol
s = new_slide()
title(s, "One pool, three independent judges per case", "Evaluation protocol")
steps = [("13 runs", "S0–S3, the four techniques, five S4 candidates; top 10 of each"),
         ("449 cases", "over 12 needs; nothing shows which run found a case"),
         ("3 of 4 judges", "0 / 1 / 2, against the narrative, with a reason; 1,347 grades"),
         ("Collective grade", "the median; kappa is measured before any discussion")]
for i, (h, d) in enumerate(steps):
    x = 0.6 + i * 3.1
    card(s, x, 1.85, 2.85, 2.6, name=h)
    badge(s, x + 0.3, 2.05, str(i + 1), d=0.55, size=17)
    text(s, x + 0.3, 2.75, 2.35, 0.4, h, size=18, color=NAVY, bold=True, font=HEAD)
    text(s, x + 0.3, 3.2, 2.35, 1.2, d, size=14)
    if i < 3:
        arrow(s, x + 2.88, 3.0, 0.2, 0.3)
counts = [("IN1", 44), ("IN2", 42), ("IN3", 47), ("IN4", 24), ("IN5", 23), ("IN6", 34), ("IN7", 26), ("IN8", 43), ("IN9", 44),
          ("IN10", 34), ("IN11", 66), ("IN12", 22)]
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

# ================================================================ 12. Results (placeholder)
s = new_slide()
title(s, "Results: lexical baseline, others being judged", "Results · draft")
P = ("pending", {"color": MUTED, "italic": True})
rows = [("Setup", "P@10", "MAP@10", "nDCG@10", "Needs", "Judges")]
rows += [("S0  baseline", "0.83", "0.67", "0.86", "IN1–IN7", "1"), ("S1  lexical", "0.89", "0.77", "0.95", "IN1–IN7", "1")]
rows += [(n, P, P, P, "IN1–IN12", "3") for n in ("S2  semantic", "S3  hybrid", "S1-reform", "S2-multi", "S2-hyde", "S3-rerank",
                                                "S4  chosen candidate")]
table(s, 0.6, 1.75, [3.6, 1.7, 1.7, 1.7, 1.9, 1.5], rows, row_h=0.46, size=14)
text(s, 0.6, 6.45, 12.1, 0.4, "S0 and S1 rows are the checkpoint results (pool: their own top 10). With the new pool and grades all rows "
     "will be recomputed together.", size=13, color=MUTED)
footer(s, 12)
notes(s, "DRAFT: fill in when the judging is finished. The checkpoint values must not be compared directly with the new "
         "ones: pool, judges and needs differ. Also to add: results per need, P-R curves, ablation, agreement.")

# ================================================================ 13. Limitations
s = new_slide()
title(s, "Limitations to keep in mind", "Discussion")
items = [("New needs favour semantic search", "IN8–IN12 use everyday words on purpose"),
         ("Two design choices saw rankings", "S2-multi was motivated by one wrong result; the LLM prompts were worded after seeing rankings"),
         ("One judge is not fully blind", "the first judge's sheets list the new cases at the end"),
         ("The pool is the limit", "recall, MAP and curves count only judged cases"),
         ("S4 is chosen on few needs", "seven to choose, five to confirm; no significance test yet")]
for i, (k, d) in enumerate(items):
    y = 1.75 + i * 0.98
    card(s, 0.6, y, 12.1, 0.84, name=k)
    badge(s, 0.8, y + 0.15, "!", d=0.54, size=16)
    text(s, 1.6, y, 4.4, 0.84, k, size=16, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 6.1, y, 6.4, 0.84, d, size=15, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 13)
notes(s, "State these before being asked. The split of the needs reduces, but does not remove, the risk of choosing S4 on the "
         "data that scores it.")

# ================================================================ 14. Next steps
s = new_slide(dark=True)
text(s, 0.6, 0.62, 12, 0.8, "Status and next steps", size=34, color=WHITE, font=HEAD, bold=True)
text(s, 0.6, 1.6, 5.6, 0.4, "DONE", size=13, color=GOLD, bold=True)
bullets(s, 0.6, 2.05, 5.6, 4.4, [
    "Semantic and hybrid search, in Solr",
    "Four techniques and five S4 candidates, run on 12 needs",
    "Judging sheets for three judges per case",
    "Lexical tests that answer the checkpoint feedback",
], size=16, color=LIGHT, spacing=14)
text(s, 7.0, 1.6, 5.6, 0.4, "NEXT", size=13, color=GOLD, bold=True)
bullets(s, 7.0, 2.05, 5.6, 4.4, [
    "Finish the judging; report the agreement",
    "Score the 13 runs; choose S4 on IN1–IN7, confirm on IN8–IN12",
    "Per-need analysis, P-R curves, ablation",
    "Report and 2-minute demo video with subtitles",
], size=16, color=LIGHT, spacing=14)
footer(s, 14, dark=True)
notes(s, "Replace this slide with the conclusions once the results exist.")

prs.save(OUT)
print(f"Wrote {OUT.relative_to(ROOT)} ({len(prs.slides)} slides)")
