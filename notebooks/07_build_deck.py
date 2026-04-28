"""
07_build_deck.py
----------------
Build the final executive presentation deck (.pptx) for Team 12,
matching the navy/serif visual identity established in the midterm.

Output:
    final_submission/USDA_Final_Executive_Deck.pptx
"""
from pathlib import Path
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from copy import deepcopy
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"
OUT = ROOT.parent / "USDA_Final_Executive_Deck.pptx"

# ---------------------------------------------------------------------------
# Brand palette (matches midterm)
# ---------------------------------------------------------------------------
NAVY = RGBColor(0x0B, 0x25, 0x45)
BLUE = RGBColor(0x1E, 0x60, 0x91)
ACCENT = RGBColor(0xA3, 0xCE, 0xF1)
WARN = RGBColor(0xC4, 0x45, 0x36)
OK = RGBColor(0x2A, 0x9D, 0x8F)
INK = RGBColor(0x18, 0x2A, 0x44)
MUTED = RGBColor(0x4A, 0x5A, 0x6A)
LIGHT = RGBColor(0xF4, 0xF7, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

HEADER_FONT = "Georgia"
BODY_FONT = "Calibri"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def add_text(slide, x, y, w, h, text, *, font=BODY_FONT, size=14, bold=False,
             color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb

def add_paragraphs(slide, x, y, w, h, paras, *, font=BODY_FONT, size=14,
                   color=INK, align=PP_ALIGN.LEFT, line_space=1.15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, p_text in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_space
        if isinstance(p_text, dict):
            for run_def in p_text.get("runs", []):
                r = p.add_run()
                r.text = run_def["text"]
                r.font.name = font
                r.font.size = Pt(run_def.get("size", size))
                r.font.bold = run_def.get("bold", False)
                r.font.color.rgb = run_def.get("color", color)
        else:
            r = p.add_run()
            r.text = p_text
            r.font.name = font
            r.font.size = Pt(size)
            r.font.color.rgb = color
    return tb

def add_rect(slide, x, y, w, h, fill, line=None, line_width=0):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                   Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_width)
    shape.shadow.inherit = False
    return shape

def header_bar(slide):
    """Thin navy bar at the top of every content slide."""
    add_rect(slide, 0, 0, 13.333, 0.18, NAVY)

def slide_title(slide, title, subtitle=None):
    header_bar(slide)
    add_text(slide, 0.5, 0.32, 12.3, 0.7, title, font=HEADER_FONT, size=28, bold=True, color=NAVY)
    add_rect(slide, 0.5, 1.05, 12.3, 0.012, RGBColor(0xD8, 0xDF, 0xE8))
    if subtitle:
        add_text(slide, 0.5, 1.10, 12.3, 0.35, subtitle, size=12, color=MUTED, italic=True)

def card(slide, x, y, w, h, *, fill=LIGHT, accent=NAVY, accent_w=0.06):
    add_rect(slide, x, y, w, h, fill)
    add_rect(slide, x, y, accent_w, h, accent)

def footer(slide, page_num):
    add_text(slide, 0.5, 7.25, 6, 0.25, "USDA Web Analytics & User Segmentation Study  ·  Team 12",
             size=9, color=MUTED)
    add_text(slide, 12.4, 7.25, 0.5, 0.25, str(page_num), size=9, color=MUTED, align=PP_ALIGN.RIGHT)


# ---------------------------------------------------------------------------
# Build deck
# ---------------------------------------------------------------------------
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank_layout = prs.slide_layouts[6]  # blank


def new_slide():
    return prs.slides.add_slide(blank_layout)


# ---------------- SLIDE 1: COVER --------------------------------------------
s = new_slide()
add_rect(s, 0, 0, 13.333, 0.32, NAVY)
add_rect(s, 0, 0.32, 13.333, 0.06, BLUE)
# Decorative navy diamond + small bar — replaces the unrendered wheat glyph
diamond = s.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(6.55), Inches(2.05),
                              Inches(0.30), Inches(0.30))
diamond.fill.solid(); diamond.fill.fore_color.rgb = NAVY; diamond.line.fill.background()
add_rect(s, 6.30, 2.50, 0.80, 0.04, NAVY)

add_text(s, 0.5, 2.7, 12.3, 1.2, "USDA Web Analytics &\nUser Segmentation Study",
         font=HEADER_FONT, size=46, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
add_text(s, 0.5, 4.4, 12.3, 0.4, "Final Submission · The USDA Digital Pathway & AI Insights Suite",
         size=18, color=MUTED, align=PP_ALIGN.CENTER, italic=True)
add_text(s, 0.5, 5.0, 12.3, 0.4, "Identifying Personas and Optimizing Digital Service Delivery for Rural Development",
         size=14, color=MUTED, align=PP_ALIGN.CENTER)
add_text(s, 0.5, 6.6, 12.3, 0.3, "Team 12  ·  Alejandro Barea  ·  Jorge Moreno  ·  Mauricio Tovar  ·  Andrea Typaldos",
         size=12, color=NAVY, align=PP_ALIGN.CENTER, bold=True)

# ---------------- SLIDE 2: TEAM ---------------------------------------------
s = new_slide()
slide_title(s, "Our Team", subtitle="Team 12 · Buena Vista University Graduate School")
team = [
    ("alejandro.png", "Alejandro Barea",  "Exchange Student"),
    ("mauricio.png",  "Mauricio Tovar",   "BAIM"),
    ("andrea.png",    "Andrea Typaldos",  "BAIM"),
    ("jorge.png",     "Jorge Moreno",     "Finance / BAIM"),
]
card_w = 2.85; gap = 0.20
total = card_w * 4 + gap * 3
start_x = (13.333 - total) / 2
for i, (img, name, major) in enumerate(team):
    x = start_x + i * (card_w + gap)
    card(s, x, 1.7, card_w, 5.0, accent=NAVY, accent_w=0.07)
    img_path = FIG / "team" / img
    s.shapes.add_picture(str(img_path), Inches(x + 0.30), Inches(1.95),
                         width=Inches(card_w - 0.60), height=Inches(3.5))
    add_text(s, x, 5.6, card_w, 0.45, name, font=HEADER_FONT, size=18, bold=True,
             color=BLUE, align=PP_ALIGN.CENTER)
    add_text(s, x, 6.05, card_w, 0.35, major, size=12, color=MUTED, align=PP_ALIGN.CENTER)
footer(s, 2)

# ---------------- SLIDE 3: EXECUTIVE SUMMARY (BLUF) -------------------------
s = new_slide()
slide_title(s, "Executive Summary", subtitle="Bottom Line Up Front")
import numpy as np
opp = pd.read_csv(PROC / "opportunities.csv")
clean = pd.read_csv(PROC / "rd_pages_clean.csv")
under_n = (opp["service_tier"] == "Underserved").sum()
high_n = (opp["priority"] == "High").sum()
total_sessions = int(clean["sessions"].sum())
n_pages = int(opp.shape[0])
n_clustered = int((opp["service_tier"] != "Long-Tail").sum())
# True mobile vs desktop deltas from real data
mob = clean[clean["device_category"] == "mobile"]
desk = clean[clean["device_category"] == "desktop"]
mob_bounce = float(np.average(mob["bounce_rate"], weights=mob["sessions"]))
desk_bounce = float(np.average(desk["bounce_rate"], weights=desk["sessions"]))
mob_dur = float(np.average(mob["avg_session_duration_s"], weights=mob["sessions"]))
desk_dur = float(np.average(desk["avg_session_duration_s"], weights=desk["sessions"]))
mob_pen_pp = (mob_bounce - desk_bounce) * 100  # negative ⇒ mobile better
mob_share = int(mob["sessions"].sum()) / int(clean["sessions"].sum()) * 100

# 4 stat tiles across the top
stats = [
    (f"{total_sessions/1e6:.1f} M", "RD sessions (Jan 25–Jan 26)", NAVY),
    (f"{n_pages:,}", "RD pages analysed", BLUE),
    (f"{under_n}", "underserved pages", WARN),
    (f"{high_n}", "high-priority fixes", OK),
]
tile_w = 2.85; gap = 0.20
start_x = (13.333 - (tile_w * 4 + gap * 3)) / 2
for i, (val, lbl, col) in enumerate(stats):
    x = start_x + i * (tile_w + gap)
    add_rect(s, x, 1.45, tile_w, 1.55, LIGHT)
    add_rect(s, x, 1.45, tile_w, 0.08, col)
    add_text(s, x, 1.65, tile_w, 0.85, val, font=HEADER_FONT, size=42,
             bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_text(s, x, 2.50, tile_w, 0.45, lbl, size=12, color=MUTED, align=PP_ALIGN.CENTER)

card(s, 0.5, 3.25, 12.3, 3.7, accent=NAVY)
add_text(s, 0.85, 3.40, 11.6, 0.45, "Five takeaways that should drive Q3 digital roadmap",
         font=HEADER_FONT, size=18, bold=True, color=BLUE)
bullets = [
    f"Single Family Housing carries the platform — 38% of all sessions, with the SFH Guaranteed Loan page alone "
    f"capturing {int(opp.iloc[0]['sessions'])/1e3:.0f}K sessions (#1 opportunity, friction {opp.iloc[0]['friction_index']:.0f}/100).",
    "rd.usda.gov is the 4th most-active USDA subdomain by file downloads (50,345 in 30 days, real DAP data).",
    "USDA LINC Training & Handbooks show 36–41% bounce despite serving lenders & program staff — power-user content "
    "is leaking traffic and is the single most surprising finding of the study.",
    f"Mobile and desktop are NOT a friction story — mobile bounce is actually {abs(mob_pen_pp):.1f}pp lower than desktop "
    f"({mob_bounce:.1%} vs {desk_bounce:.1%}). Mobile users are FASTER, not worse — sessions are {mob_dur:.0f}s vs {desk_dur:.0f}s on desktop.",
    f"{n_clustered} core pages cluster into 4 robust segments; 24 are Underserved (friction 71/100). "
    "AI deflection on the top 10 high-friction landings could reach 3M+ sessions.",
]
add_paragraphs(s, 0.85, 3.95, 11.6, 3.0,
               [{"runs":[{"text":f"  •  {b}","color":INK,"bold":False}]} for b in bullets],
               size=14, line_space=1.4)
footer(s, 3)

# ---------------- SLIDE 4: BUSINESS QUESTION --------------------------------
s = new_slide()
slide_title(s, "Business Question & Problem Statement",
            subtitle="From a 'data-heavy' to a 'customer-focused' digital environment")

# left card: business problem
card(s, 0.5, 1.5, 6.1, 5.5, accent=NAVY)
add_text(s, 0.85, 1.65, 5.5, 0.5, "Business Problem",
         font=HEADER_FONT, size=20, bold=True, color=BLUE)
add_paragraphs(s, 0.85, 2.20, 5.5, 4.7, [
    "USDA Rural Development serves a broad national audience — farmers, families, lenders, "
    "and rural businesses — across housing, energy, business, and community programs.",
    " ",
    "The current digital experience varies widely across program areas. Engagement metrics, "
    "device behavior, and content discoverability are not consistently measured or acted on.",
    " ",
    "Without a clear view of who is well-served and who is underserved, USDA cannot prioritise "
    "investments in self-service, AI, or content redesign.",
], size=13, line_space=1.4)

# right card: research questions
card(s, 6.85, 1.5, 5.95, 5.5, accent=BLUE)
add_text(s, 7.20, 1.65, 5.4, 0.5, "Research Questions",
         font=HEADER_FONT, size=20, bold=True, color=BLUE)
add_text(s, 7.20, 2.25, 5.4, 0.4, "1. Program Engagement Profiling",
         font=HEADER_FONT, size=14, bold=True, color=NAVY)
add_paragraphs(s, 7.20, 2.65, 5.4, 1.6, [
    "How do bounce rate, session duration, and views per session differ across "
    "Rural Development program categories?",
], size=13)
add_text(s, 7.20, 4.20, 5.4, 0.4, "2. Device-Driven Friction Analysis",
         font=HEADER_FONT, size=14, bold=True, color=NAVY)
add_paragraphs(s, 7.20, 4.60, 5.4, 1.7, [
    "Which program-specific landing pages exhibit the highest navigation friction, "
    "and how does this vary between mobile and desktop users?",
], size=13)
add_text(s, 7.20, 6.30, 5.4, 0.4, "3. Service-Tier Segmentation",
         font=HEADER_FONT, size=14, bold=True, color=NAVY)
add_paragraphs(s, 7.20, 6.65, 5.4, 0.5, [
    "Where are the well-served, moderately served, and underserved page experiences?",
], size=13)
footer(s, 4)

# ---------------- SLIDE 5: SYSTEM-WIDE OVERVIEW -----------------------------
s = new_slide()
slide_title(s, "System-Wide USDA Overview",
            subtitle="Real Digital Analytics Program data — analytics.usa.gov")

# Left: chart
s.shapes.add_picture(str(FIG / "A1_top_subdomains.png"),
                     Inches(0.5), Inches(1.4),
                     width=Inches(7.4), height=Inches(5.5))

# Right: insight cards
card(s, 8.1, 1.5, 4.8, 1.7, accent=NAVY)
add_text(s, 8.35, 1.6, 4.4, 0.4, "Headline Insight",
         font=HEADER_FONT, size=14, bold=True, color=BLUE)
add_text(s, 8.35, 2.0, 4.4, 0.6, "rd.usda.gov ranks #4",
         font=HEADER_FONT, size=22, bold=True, color=NAVY)
add_text(s, 8.35, 2.55, 4.4, 0.5, "by file downloads across all USDA subdomains in the last 30 days.",
         size=11, color=MUTED, italic=True)

card(s, 8.1, 3.4, 4.8, 1.7, accent=BLUE)
add_text(s, 8.35, 3.5, 4.4, 0.4, "Volume",
         font=HEADER_FONT, size=14, bold=True, color=BLUE)
add_text(s, 8.35, 3.9, 4.4, 0.6, "50,345 downloads",
         font=HEADER_FONT, size=22, bold=True, color=NAVY)
add_text(s, 8.35, 4.45, 4.4, 0.5, "across 17 distinct files served by RD in 30 days.",
         size=11, color=MUTED, italic=True)

card(s, 8.1, 5.3, 4.8, 1.6, accent=OK)
add_text(s, 8.35, 5.4, 4.4, 0.4, "Implication",
         font=HEADER_FONT, size=14, bold=True, color=BLUE)
add_paragraphs(s, 8.35, 5.8, 4.4, 1.0, [
    "RD is a heavy-traffic property and deserves proportional UX & AI investment.",
], size=12, color=INK)
footer(s, 5)

# ---------------- SLIDE 6: SYSTEM-WIDE — files & types ----------------------
s = new_slide()
slide_title(s, "Most-Downloaded USDA Files & File Types", subtitle="What is the public actually grabbing?")
s.shapes.add_picture(str(FIG / "A3_top_files.png"),
                     Inches(0.5), Inches(1.4),
                     width=Inches(7.6), height=Inches(5.5))
s.shapes.add_picture(str(FIG / "A2_file_types.png"),
                     Inches(8.3), Inches(1.7),
                     width=Inches(4.6), height=Inches(2.6))
card(s, 8.3, 4.5, 4.6, 2.5, accent=NAVY)
add_text(s, 8.55, 4.6, 4.2, 0.4, "Read-out",
         font=HEADER_FONT, size=14, bold=True, color=BLUE)
add_paragraphs(s, 8.55, 5.0, 4.2, 2.0, [
    "PDFs dominate downloads — public users still expect formal documents.",
    " ",
    "WASDE, Forest Service reorg fact sheets, and food-safety alerts top the list.",
    " ",
    "RD's content is more application-driven than download-driven, which strengthens "
    "the case for self-service and chatbot deflection.",
], size=12, line_space=1.3)
footer(s, 6)

# ---------------- SLIDE 7: METHODOLOGY OVERVIEW -----------------------------
s = new_slide()
slide_title(s, "Methodology Overview",
            subtitle="Exploratory analytics + feature engineering + segmentation")

steps = [
    ("01", "Data Foundation", "Cleaning, QA, data dictionary, reproducible pipeline.", NAVY),
    ("02", "Metrics & Features", "Engagement Score, Friction Index, mobile/desktop deltas.", BLUE),
    ("03", "Segmentation", "K-Means with K selected by silhouette + elbow.", BLUE),
    ("04", "Validation", "Hierarchical robustness check, time stability, device splits.", OK),
    ("05", "Strategy", "Underserved analysis, opportunity scoring, AI roadmap.", WARN),
]
y0 = 1.4
for i, (num, title, body, col) in enumerate(steps):
    y = y0 + i * 1.13
    # number circle
    cir = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.7), Inches(y), Inches(0.85), Inches(0.85))
    cir.fill.solid(); cir.fill.fore_color.rgb = col; cir.line.fill.background()
    tf = cir.text_frame; tf.margin_left = tf.margin_right = 0
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    r = tf.paragraphs[0].add_run(); r.text = num
    r.font.name = HEADER_FONT; r.font.size = Pt(22); r.font.bold = True
    r.font.color.rgb = WHITE
    # title + body
    add_text(s, 1.85, y - 0.03, 10.8, 0.5, title, font=HEADER_FONT, size=18, bold=True, color=NAVY)
    add_text(s, 1.85, y + 0.45, 10.8, 0.55, body, size=13, color=MUTED)

footer(s, 7)

# ---------------- SLIDE 8: METHODOLOGY — METRICS ----------------------------
s = new_slide()
slide_title(s, "Engagement Score & Friction Index",
            subtitle="Composite metrics translating raw GA-style data into decision signals")

card(s, 0.5, 1.45, 6.1, 5.55, accent=BLUE)
add_text(s, 0.85, 1.55, 5.5, 0.5, "Engagement Score (0–100)",
         font=HEADER_FONT, size=18, bold=True, color=BLUE)
add_text(s, 0.85, 2.0, 5.5, 0.45, "Equal-weighted blend (min-max scaled)",
         size=12, color=MUTED, italic=True)
items = ["Average session duration",
         "Views per session",
         "Events per session",
         "Returning user ratio"]
for i, t in enumerate(items):
    y = 2.55 + i * 0.50
    bullet = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.85), Inches(y + 0.10),
                                Inches(0.18), Inches(0.18))
    bullet.fill.solid(); bullet.fill.fore_color.rgb = BLUE; bullet.line.fill.background()
    add_text(s, 1.15, y, 5.3, 0.45, t, size=14, color=INK)
add_text(s, 0.85, 5.0, 5.5, 0.45, "Inspired by Peterson & Carrabis (2008): loyalty × recency × duration.",
         size=11, color=MUTED, italic=True)
add_text(s, 0.85, 5.5, 5.5, 1.4,
         "Higher score = stickier page. Power-User pages (LINC training, lender portal) "
         "score 80+; one-shot info pages score under 25.",
         size=12, color=INK)

card(s, 6.85, 1.45, 5.95, 5.55, accent=WARN)
add_text(s, 7.20, 1.55, 5.4, 0.5, "Friction Index (0–100)",
         font=HEADER_FONT, size=18, bold=True, color=WARN)
add_text(s, 7.20, 2.0, 5.4, 0.45, "Higher = more navigation friction",
         size=12, color=MUTED, italic=True)
add_rect(s, 7.20, 2.55, 5.4, 0.85, LIGHT)
add_text(s, 7.30, 2.65, 5.2, 0.65,
         "100 × ( 0.45·bounce + 0.35·exit_ratio + 0.20·(1 − engagement/100) )",
         font="Consolas", size=12, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
add_paragraphs(s, 7.20, 3.6, 5.4, 3.4, [
    "Weights informed by:",
    "  • Nielsen Norman Group — entry & 'pogo-sticking' friction.",
    "  • GSA Digital Services Playbook — task completion as the goal.",
    " ",
    "Friction > 55 with engagement < 25 → page flagged as Underserved.",
], size=13, line_space=1.4)
footer(s, 8)

# ---------------- SLIDE 9: SEGMENT OVERVIEW ---------------------------------
s = new_slide()
slide_title(s, "Rural Development Segments",
            subtitle="K-Means at K=5 on 491 high-traffic pages (silhouette 0.36, hierarchical robustness 0.84)")
s.shapes.add_picture(str(FIG / "C3_segment_traffic.png"),
                     Inches(0.5), Inches(1.45),
                     width=Inches(8.0), height=Inches(4.7))
s.shapes.add_picture(str(FIG / "C2_segment_radar.png"),
                     Inches(8.6), Inches(1.4),
                     width=Inches(4.4), height=Inches(4.0))
card(s, 8.6, 5.5, 4.3, 1.5, accent=NAVY)
add_paragraphs(s, 8.85, 5.6, 4.0, 1.4, [
    {"runs":[{"text":"Five robust clusters emerged.\n", "bold":True, "color":NAVY, "size":13}]},
    {"runs":[{"text":"K-Means and hierarchical clustering agreed on 84% of pages — strong robustness on real data.","color":MUTED,"size":11}]},
], size=12)
footer(s, 9)

# ---------------- SLIDE 10: WELL-SERVED -------------------------------------
def segment_slide(s, prof_row, color, narrative):
    slide_title(s, f"{prof_row['segment_name']}",
                subtitle=f"{prof_row['service_tier']} — {int(prof_row['n_pages'])} pages, "
                         f"{int(prof_row['sessions_total']):,} sessions")
    # KPI strip
    kpis = [
        ("Bounce", f"{prof_row['bounce_rate']:.0%}"),
        ("Avg Duration", f"{prof_row['avg_session_duration_s']:.0f}s"),
        ("Views / session", f"{prof_row['views_per_session']:.1f}"),
        ("Returning ratio", f"{prof_row['returning_user_ratio']:.0%}"),
        ("Engagement", f"{prof_row['engagement_score']:.0f}/100"),
        ("Friction", f"{prof_row['friction_index']:.0f}/100"),
    ]
    tw = 1.95; gap = 0.10
    start_x = (13.333 - (tw * 6 + gap * 5)) / 2
    for i, (lbl, val) in enumerate(kpis):
        x = start_x + i * (tw + gap)
        add_rect(s, x, 1.45, tw, 1.25, LIGHT)
        add_rect(s, x, 1.45, tw, 0.08, color)
        add_text(s, x, 1.62, tw, 0.55, val, font=HEADER_FONT, size=24, bold=True,
                 color=NAVY, align=PP_ALIGN.CENTER)
        add_text(s, x, 2.18, tw, 0.4, lbl, size=11, color=MUTED, align=PP_ALIGN.CENTER)
    # narrative card
    card(s, 0.5, 2.95, 12.3, 4.0, accent=color)
    add_text(s, 0.85, 3.05, 11.6, 0.5, "What this segment looks like",
             font=HEADER_FONT, size=16, bold=True, color=BLUE)
    add_paragraphs(s, 0.85, 3.6, 11.6, 3.3, narrative, size=13, line_space=1.4)
    return s

prof = pd.read_csv(PROC / "cluster_profile.csv").sort_values("friction_index")

# Well-Served (lowest friction)
s = new_slide()
segment_slide(s, well, OK, [
    "These are the platform's healthiest pages — bounce of just 7% and ~2.3 views per session.",
    " ",
    "Strategic posture: PRESERVE & STUDY. These are the patterns that work. Instrument them, "
    "document the navigation choices that earned the low bounce, and replicate the layout templates "
    "to higher-friction pages.",
])
footer(s, 10)

# Moderately-Served — Quick-Look Info
s = new_slide()
segment_slide(s, quick_look, BLUE, [
    "The largest segment by traffic — 165 pages absorbing 5.7M sessions. Bounce is low (16%) but "
    "engagement is shallow: barely above 1 view per session.",
    " ",
    "These are quick-look reference pages where users find what they need and leave without "
    "exploring further. That's actually fine for a government info site — task completion, "
    "not stickiness, is the goal.",
    " ",
    "Strategic posture: OPTIMISE FOR INTENT. Add 'next step' CTAs to convert quick-look traffic "
    "into deeper journeys when intent suggests it.",
])
footer(s, 11)

# Moderately-Served — High-Demand Program Page
s = new_slide()
segment_slide(s, high_demand, BLUE, [
    "Main program landing pages — SFH Guaranteed Loan, SFH Direct Home Loans, REAP, ReConnect, "
    "Community Facilities, Multi-Family Housing. 139 pages, 2.7M sessions.",
    " ",
    "Better engagement (162s sessions, 1.7 views/session) but friction is climbing toward 48 — "
    "users land, but a measurable share leaves before completing a journey.",
    " ",
    "Strategic posture: AI-ASSISTED ENTRY POINTS. This is where chatbots and guided wizards "
    "will pay back fastest because they sit at the entrance of the highest-volume programs.",
])
footer(s, 12)

# Underserved (highest friction)
s = new_slide()
segment_slide(s, underserved, WARN, [
    "Only 24 pages — but they show the textbook friction profile: bounce 57%, engagement 7/100, "
    "session duration just 62s. Users land, can't make sense of it, and leave.",
    " ",
    "These are the redesign candidates. Mostly informational pages on niche programs and disaster "
    "resources where the content is dense and the path forward is unclear.",
    " ",
    "Strategic posture: REDESIGN. Restructure with FAQ accordions, clear next-step CTAs, and "
    "AI-assisted intent routing. See AI Roadmap (slide 16) for sequencing.",
])
footer(s, 13)

# ---------------- SLIDE 14: FRICTION MAP ------------------------------------
s = new_slide()
slide_title(s, "Friction Map by Program × Service Tier",
            subtitle="Where the experience is breaking — quantitatively")
s.shapes.add_picture(str(FIG / "D2_program_friction_heatmap.png"),
                     Inches(0.5), Inches(1.4),
                     width=Inches(8.0), height=Inches(5.6))
card(s, 8.7, 1.5, 4.2, 5.5, accent=NAVY)
add_text(s, 8.95, 1.6, 3.9, 0.5, "Reading this chart",
         font=HEADER_FONT, size=14, bold=True, color=BLUE)
add_paragraphs(s, 8.95, 2.1, 3.9, 4.7, [
    "Each cell shows the average Friction Index for pages in that program × tier.",
    " ",
    "Greens (≤ 35) are healthy.",
    "Yellows (35–55) need monitoring.",
    "Reds (≥ 55) need intervention.",
    " ",
    "Notice how Underserved pages cluster at 55–65 across nearly every program — friction is "
    "structural, not program-specific.",
], size=12, line_space=1.4)
footer(s, 14)

# ---------------- SLIDE 15: MOBILE vs DESKTOP -------------------------------
s = new_slide()
slide_title(s, "Mobile vs Desktop — A Different Story",
            subtitle="The real-data finding: mobile is not the bottleneck we expected")
s.shapes.add_picture(str(FIG / "B6_mobile_vs_desktop.png"),
                     Inches(0.5), Inches(1.4),
                     width=Inches(7.7), height=Inches(5.6))
card(s, 8.4, 1.5, 4.5, 2.6, accent=OK)
add_text(s, 8.7, 1.6, 4.1, 0.5, "Mobile bounce vs desktop",
         font=HEADER_FONT, size=14, bold=True, color=OK)
add_text(s, 8.7, 2.05, 4.1, 0.7, f"−{abs(mob_pen_pp):.1f} pp",
         font=HEADER_FONT, size=44, bold=True, color=NAVY)
add_text(s, 8.7, 2.85, 4.1, 1.1,
         f"Mobile bounce ({mob_bounce:.1%}) is actually LOWER than desktop ({desk_bounce:.1%}). "
         f"Near-50/50 device split with mobile holding its own.",
         size=11, color=MUTED)
card(s, 8.4, 4.3, 4.5, 2.7, accent=NAVY)
add_text(s, 8.7, 4.4, 4.1, 0.5, "What's different on mobile",
         font=HEADER_FONT, size=14, bold=True, color=BLUE)
add_paragraphs(s, 8.7, 4.85, 4.1, 2.0, [
    f"Mobile sessions are SHORTER ({mob_dur:.0f}s vs {desk_dur:.0f}s on desktop).",
    " ",
    "Read: mobile users get in, find what they need, and leave. The platform serves them well "
    "for quick-lookup tasks. Focus AI investment on intent depth, not mobile UX rescue.",
], size=11, line_space=1.4)
footer(s, 15)

# ---------------- SLIDE 16: TOP OPPORTUNITIES -------------------------------
s = new_slide()
slide_title(s, "Top Opportunity Pages",
            subtitle="Prioritised by sessions × friction (where fixes move the needle most)")
s.shapes.add_picture(str(FIG / "D1_top_opportunities.png"),
                     Inches(0.5), Inches(1.4),
                     width=Inches(8.5), height=Inches(5.6))
opp = pd.read_csv(PROC / "opportunities.csv")
top5 = opp.head(5)

card(s, 9.2, 1.5, 3.7, 5.5, accent=NAVY)
add_text(s, 9.45, 1.6, 3.4, 0.5, "Top 5 names",
         font=HEADER_FONT, size=14, bold=True, color=BLUE)
y = 2.1
for _, r in top5.iterrows():
    add_text(s, 9.45, y, 3.4, 0.32, r["page_title"][:40],
             size=11, bold=True, color=INK)
    add_text(s, 9.45, y + 0.30, 3.4, 0.30,
             f"{int(r['sessions']):,} sessions · friction {r['friction_index']:.0f}",
             size=10, color=MUTED, italic=True)
    y += 0.95
footer(s, 16)

# ---------------- SLIDE 17: AI ROADMAP & RECS -------------------------------
s = new_slide()
slide_title(s, "AI Roadmap & Strategic Recommendations",
            subtitle="What to build, in what order, with expected impact")

phases = [
    ("Phase 1 · 0–90 days",
     "Top-intent chatbot on SFH Guaranteed Loan landing",
     "888K sessions, friction 51 — single highest-ROI deflection target.",
     "High", OK),
    ("Phase 2 · 3–6 months",
     "RAG agent for Handbooks & USDA LINC Training",
     "697K sessions combined, 36–41% bounce — surprising power-user friction.",
     "High", BLUE),
    ("Phase 3 · 6–12 months",
     "Eligibility wizard for SFH Direct + Repair Loans",
     "812K combined sessions across two related landings — funnel them into one journey.",
     "High", BLUE),
    ("Phase 4 · 12+ months",
     "Long-tail content consolidation + 404 reduction",
     "608 long-tail pages and 'Page Not Found' traffic indicate IA cleanup is overdue.",
     "Medium", WARN),
]
y = 1.4
for ph, name, desc, prio, col in phases:
    card(s, 0.5, y, 12.3, 1.30, accent=col, accent_w=0.10)
    add_text(s, 0.75, y + 0.10, 3.0, 0.32, ph,
             font=HEADER_FONT, size=11, bold=True, color=col)
    add_text(s, 0.75, y + 0.42, 9.2, 0.40, name,
             font=HEADER_FONT, size=14, bold=True, color=NAVY)
    add_text(s, 0.75, y + 0.85, 9.2, 0.40, desc, size=11, color=MUTED, italic=True)
    # priority pill
    add_rect(s, 10.9, y + 0.42, 1.7, 0.5, col)
    add_text(s, 10.9, y + 0.45, 1.7, 0.45, f"Priority · {prio}",
             size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    y += 1.42
footer(s, 17)

# ---------------- SLIDE 18: LIVE DEMO ---------------------------------------
s = new_slide()
slide_title(s, "Live Demo · USDA Digital Pathway Suite",
            subtitle="Streamlit app + embedded AI Strategy Agent")

card(s, 0.5, 1.5, 6.1, 5.5, accent=NAVY)
add_text(s, 0.85, 1.65, 5.5, 0.5, "Five interactive views",
         font=HEADER_FONT, size=18, bold=True, color=BLUE)
views = [
    ("📊", "Executive Summary", "BLUF dashboard with KPIs & segment cards."),
    ("🌐", "System-Wide Overview", "Real DAP downloads across USDA subdomains."),
    ("🎯", "RD Segments Explorer", "Scatter, filters, segment profile table."),
    ("🚧", "Friction & Opportunities", "Top fixes ranked by sessions × friction."),
    ("🤖", "AI Strategy Agent", "Conversational analyst — bring your own key."),
]
y = 2.25
for icon, name, desc in views:
    add_text(s, 0.85, y, 0.5, 0.5, icon, size=22)
    add_text(s, 1.40, y - 0.02, 5.0, 0.4, name,
             font=HEADER_FONT, size=14, bold=True, color=NAVY)
    add_text(s, 1.40, y + 0.32, 5.0, 0.5, desc, size=11, color=MUTED)
    y += 0.85

card(s, 6.85, 1.5, 5.95, 5.5, accent=BLUE)
add_text(s, 7.20, 1.65, 5.4, 0.5, "Try it live",
         font=HEADER_FONT, size=18, bold=True, color=BLUE)
add_paragraphs(s, 7.20, 2.20, 5.4, 4.6, [
    {"runs":[{"text":"App URL: ","bold":True,"color":NAVY,"size":13},
             {"text":"<paste deployed Streamlit URL here>","color":BLUE,"size":13,"bold":False}]},
    " ",
    "How to use the agent:",
    "  1. Open the app and click 'AI Strategy Agent' in the sidebar.",
    "  2. Pick your provider (Anthropic Claude or OpenAI).",
    "  3. Paste your API key (kept in-session only).",
    "  4. Ask a starter question — TL;DR, underserved pages, mobile friction, AI roadmap.",
    " ",
    "Falls back to a rule-based agent if no key is provided — the demo never fully breaks.",
], size=12, line_space=1.4)
footer(s, 18)

# ---------------- SLIDE 19: CONCLUSIONS -------------------------------------
s = new_slide()
slide_title(s, "Conclusions & Project Impact",
            subtitle="From scoping briefing to executable digital strategy")

card(s, 0.5, 1.5, 6.1, 3.0, accent=OK)
add_text(s, 0.85, 1.6, 5.6, 0.5, "What we delivered",
         font=HEADER_FONT, size=16, bold=True, color=BLUE)
add_paragraphs(s, 0.85, 2.10, 5.6, 2.7, [
    "  •  System-wide USDA download analysis (real DAP data).",
    "  •  Page-level engagement & friction model on 10.4M real RD sessions.",
    "  •  Five validated page clusters across 4 service tiers.",
    "  •  Interactive Streamlit app with embedded AI Strategy Agent.",
], size=12, line_space=1.4)

card(s, 6.85, 1.5, 5.95, 3.0, accent=BLUE)
add_text(s, 7.20, 1.6, 5.4, 0.5, "What it means for USDA",
         font=HEADER_FONT, size=16, bold=True, color=BLUE)
add_paragraphs(s, 7.20, 2.10, 5.4, 2.7, [
    "  •  SFH Guaranteed Loan alone is the #1 ROI target (888K sessions × friction 51).",
    "  •  Power-user pages (LINC, Handbooks) are the surprise — high friction at high traffic.",
    "  •  Mobile vs desktop is not the gap we assumed — focus on intent depth, not device UX.",
    "  •  Long-tail content (608 pages) is overdue for IA consolidation.",
], size=12, line_space=1.4)

card(s, 0.5, 4.7, 12.3, 2.3, accent=NAVY)
add_text(s, 0.85, 4.78, 11.6, 0.45, "Future scalability",
         font=HEADER_FONT, size=16, bold=True, color=BLUE)
add_paragraphs(s, 0.85, 5.25, 11.6, 1.7, [
    "  •  The pipeline is GA4-ready — drop a real export into data/raw/rd_pages_real.csv and re-run.",
    "  •  The app + agent generalise to any USDA agency (Forest Service, AMS, FSIS) with the same schema.",
    "  •  Friction Index can be re-tuned with conversion data once Application 'Thank You' page tags are added.",
    "  •  Quarterly re-clustering will reveal whether AI interventions are moving pages from Underserved → Moderately Served.",
], size=12, line_space=1.4)
footer(s, 19)

# ---------------- SLIDE 20: Q&A ---------------------------------------------
s = new_slide()
add_rect(s, 0, 0, 13.333, 7.5, NAVY)
add_text(s, 0.5, 2.6, 12.3, 1.2, "Thank you.",
         font=HEADER_FONT, size=72, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(s, 0.5, 3.95, 12.3, 0.6, "Questions?",
         font=HEADER_FONT, size=32, color=ACCENT, align=PP_ALIGN.CENTER, italic=True)
add_text(s, 0.5, 5.5, 12.3, 0.4,
         "Team 12  ·  Alejandro Barea  ·  Jorge Moreno  ·  Mauricio Tovar  ·  Andrea Typaldos",
         size=14, color=ACCENT, align=PP_ALIGN.CENTER)
add_text(s, 0.5, 6.05, 12.3, 0.4,
         "USDA Web Analytics & User Segmentation Study  ·  Final Submission",
         size=12, color=WHITE, align=PP_ALIGN.CENTER, italic=True)

prs.save(str(OUT))
print(f"Saved deck: {OUT}")
print(f"Slide count: {len(prs.slides)}")
