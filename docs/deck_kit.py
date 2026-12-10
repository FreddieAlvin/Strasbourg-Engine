"""Drawing helpers of the final deck."""
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]

NAVY = RGBColor(0x14, 0x21, 0x3D)     # dominant: titles, dark slides, S1
GOLD = RGBColor(0xE0, 0xA1, 0x00)     # accent: motif circles, highlights
STEEL = RGBColor(0x9A, 0xA5, 0xB8)    # S0 / secondary
INK = RGBColor(0x2D, 0x34, 0x45)      # body text
MUTED = RGBColor(0x6B, 0x72, 0x80)    # captions
PANEL = RGBColor(0xF1, 0xF3, 0xF7)    # card background
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xB4, 0x23, 0x18)
GREEN = RGBColor(0x1E, 0x7A, 0x46)
HEAD, BODY, MONO = "Georgia", "Arial", "Courier New"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W = 13.333


def text(slide, x, y, w, h, content, size=16, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, italic=False, name=None, spacing=None):
    """content: str, or list of paragraphs; a paragraph is a str or a list of (text, {options}) runs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paragraphs = content if isinstance(content, list) else [content]
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        runs = para if isinstance(para, list) else [(para, {})]
        for t, opt in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = opt.get("font", font)
            f.size = Pt(opt.get("size", size))
            f.bold = opt.get("bold", bold)
            f.italic = opt.get("italic", italic)
            f.color.rgb = opt.get("color", color)
    return box


def bullets(slide, x, y, w, h, items, size=16, color=INK, spacing=8):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(spacing)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.25)))
        pPr.set("indent", str(-Inches(0.25)))
        bu = pPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar", {"char": "•"})
        pPr.append(bu)
        runs = item if isinstance(item, list) else [(item, {})]
        for t, opt in runs:
            r = p.add_run()
            r.text = t
            r.font.name = BODY
            r.font.size = Pt(opt.get("size", size))
            r.font.bold = opt.get("bold", False)
            r.font.color.rgb = opt.get("color", color)
    return box


def shape(slide, kind, x, y, w, h, fill, line=None, name=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def card(slide, x, y, w, h, fill=PANEL, name=None):
    c = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, name=name)
    c.adjustments[0] = 0.06
    return c


def badge(slide, x, y, label, d=0.5, fill=GOLD, color=NAVY, size=16):
    """Motif: a gold circle with a number or letter."""
    c = shape(slide, MSO_SHAPE.OVAL, x, y, d, d, fill)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = HEAD, Pt(size), True, color
    return c


def title(slide, t, kicker=None):
    if kicker:
        text(slide, 0.6, 0.36, 9, 0.28, kicker.upper(), size=12, color=GOLD, bold=True, name="Kicker")
    text(slide, 0.6, 0.72, 12.1, 0.8, t, size=34, color=NAVY, font=HEAD, bold=True, name="Title")


def footer(slide, n, dark=False):
    text(slide, 0.6, 7.0, 8, 0.25, "Strasbourg Engine · Final system", size=10,
         color=STEEL if dark else MUTED, name="Footer")
    text(slide, W - 1.1, 7.0, 0.5, 0.25, str(n), size=10, color=STEEL if dark else MUTED,
         align=PP_ALIGN.RIGHT, name="Slide number")


def new_slide(dark=False):
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = NAVY if dark else WHITE
    return s


def style_chart(chart, legend=True, size=12):
    chart.font.name = BODY
    chart.font.size = Pt(size)
    chart.font.color.rgb = INK
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(12)
    va = chart.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xE2, 0xE5, 0xEA)
    va.format.line.fill.background()
    va.tick_labels.font.color.rgb = MUTED
    va.tick_labels.font.size = Pt(11)
    ca = chart.category_axis
    ca.format.line.color.rgb = RGBColor(0xC9, 0xCE, 0xD6)
    ca.tick_labels.font.color.rgb = INK
    ca.tick_labels.font.size = Pt(12)


def color_series(chart, colors):
    for series, col in zip(chart.plots[0].series, colors):
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = col
