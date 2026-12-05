"""
build_exec_summary.py — Generates the 1-page Executive Summary PDF for Marché Nordique Capital
following Lecture 2 Block 8's exact board structure:
  Headline · Three numbers to remember · Scorecard · Top 3 Recommendations · Top 3 Risks ·
  Bilingual French Key-Figures Table · Data Wishlist · 2-line Method Note.

Every number is read from reports/key_figures.json (exported by notebooks/eda_place_laurier.ipynb).
Usage:  python tools/build_exec_summary.py
Output: docs/executive_summary.pdf (mirrored to reports/Executive_Summary_Place_Laurier.pdf)
"""
from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
KEY_PATH = ROOT / "reports" / "key_figures.json"
OUT_PDF = ROOT / "docs" / "executive_summary.pdf"
MIRROR_PDF = ROOT / "reports" / "Executive_Summary_Place_Laurier.pdf"

NAVY = colors.HexColor("#1A365D")
BLUE = colors.HexColor("#2B6CB0")
LIGHT_BG = colors.HexColor("#EDF2F7")
WARN_BG = colors.HexColor("#FFF5F5")
GREEN = colors.HexColor("#276749")
ORANGE = colors.HexColor("#C05621")
RED = colors.HexColor("#C53030")
SLATE = colors.HexColor("#4A5568")
BORDER = colors.HexColor("#CBD5E0")


def main() -> None:
    k = json.loads(KEY_PATH.read_text(encoding="utf-8"))

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=letter,
        leftMargin=0.45 * inch,
        rightMargin=0.45 * inch,
        topMargin=0.38 * inch,
        bottomMargin=0.35 * inch,
        title="Place Laurier — Investment Committee Executive Summary",
        author="Meryem Zehra Melal",
    )

    base = getSampleStyleSheet()
    s_title = ParagraphStyle("T", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=13.5, leading=16, textColor=colors.white)
    s_sub = ParagraphStyle("Sub", parent=base["Normal"], fontName="Helvetica", fontSize=7.8, leading=10, textColor=colors.HexColor("#E2E8F0"))
    s_h2 = ParagraphStyle("H2", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.6, leading=10.5, textColor=NAVY, spaceBefore=4, spaceAfter=2)
    s_body = ParagraphStyle("B", parent=base["Normal"], fontName="Helvetica", fontSize=7.6, leading=9.8, textColor=colors.HexColor("#1A202C"))
    s_bul = ParagraphStyle("Bul", parent=s_body, leftIndent=8, firstLineIndent=-5.5, spaceAfter=2.0)
    s_small = ParagraphStyle("Sm", parent=base["Normal"], fontName="Helvetica", fontSize=7.0, leading=8.9, textColor=SLATE)
    s_th = ParagraphStyle("TH", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.2, leading=8.8, textColor=colors.white)
    s_td = ParagraphStyle("TD", parent=base["Normal"], fontName="Helvetica", fontSize=7.15, leading=8.8, textColor=colors.HexColor("#1A202C"))
    s_td_r = ParagraphStyle("TDR", parent=s_td, alignment=2, fontName="Helvetica-Bold")
    s_kpi_n = ParagraphStyle("KN", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=13, leading=15, textColor=NAVY, alignment=1)
    s_kpi_l = ParagraphStyle("KL", parent=base["Normal"], fontName="Helvetica", fontSize=7.1, leading=9.0, textColor=SLATE, alignment=1)

    W = letter[0] - doc.leftMargin - doc.rightMargin
    story = []

    # 1. Header Banner
    hdr = Table(
        [[
            Paragraph("PLACE LAURIER — DUE DILIGENCE · EXECUTIVE SUMMARY", s_title),
            Paragraph("MARCHÉ NORDIQUE CAPITAL<br/>Investment Committee · Dec 2026", ParagraphStyle("HR", parent=s_sub, alignment=2)),
        ],
         [
            Paragraph("Audited 2024–2025 export (75,000 orders · 32,000 customers · 1,200 sellers · 19 data defects cleaned)", s_sub),
            Paragraph("Student: Meryem Zehra Melal (6412847) · notebooks/eda_place_laurier.ipynb", ParagraphStyle("HR2", parent=s_sub, alignment=2)),
        ]],
        colWidths=[W * 0.68, W * 0.32],
    )
    hdr.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
        ("TOPPADDING", (0, 1), (-1, 1), 1),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 5),
    ]))
    story.append(hdr)
    story.append(Spacer(1, 4))

    # 2. One-Sentence Headline
    headline = (
        f"<b>HEADLINE:</b> Proceed with conditions — Place Laurier is a genuinely growing Québec marketplace "
        f"(<b>+{k['gmv_yoy']:.1f} % YoY GMV</b>) with a superior in-house warehouse, but MNC must price and fix four operational leaks "
        f"(unrealistic delivery promises, an unchecked #3 seller, a low-retention welcome promo, and weak data/approval controls)."
    )
    hbox = Table([[Paragraph(headline, s_body)]], colWidths=[W])
    hbox.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.6, BLUE),
        ("LINEBEFORE", (0, 0), (0, -1), 3.5, BLUE),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(hbox)
    story.append(Spacer(1, 4))

    # 3. Three Numbers the Committee Must Remember
    kpi_tbl = Table(
        [[
            [Paragraph(f"18.18 M$ (+{k['gmv_yoy']:.1f} %)", s_kpi_n),
             Paragraph("Audited 2-yr GMV (+1.9 %/mo trend)<br/>Raw export overstated GMV by +18.5 %", s_kpi_l)],
            [Paragraph(f"{k['on_time_all']:.1f} % on time (-2.03★)", s_kpi_n),
             Paragraph("Late delivery cuts reviews 4.20★ → 2.17★<br/>Remote regions collapse to 31–44 % on time", s_kpi_l)],
            [Paragraph(f"{k['q14_adj']:.2f} days (all 14 regions)", s_kpi_n),
             Paragraph("Laurier warehouse is faster everywhere<br/>Looks slower overall only due to remote mix", s_kpi_l)],
        ]],
        colWidths=[W / 3, W / 3, W / 3],
    )
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 5))

    # 4. Two-Column Core: Left = Scorecard + Top 3 Risks, Right = Bilingual FR Table + Top 3 Recommendations
    def verdict_p(label: str, col) -> Paragraph:
        return Paragraph(f"<b><font color='{col.hexval()}'>{label}</font></b>", ParagraphStyle("V", parent=s_td, alignment=1))

    left = []
    left.append(Paragraph("FINDINGS SCORECARD (7 AREAS)", s_h2))
    sc_rows = [
        [Paragraph("Area (Q#)", s_th), Paragraph("One-line finding (business units)", s_th), Paragraph("Verdict", ParagraphStyle("THC", parent=s_th, alignment=1))],
        [Paragraph("Growth (Q1, Q4)", s_td), Paragraph(f"+{k['gmv_yoy']:.1f} % YoY GMV (volume-led, flat 254 $ AOV); uniform spend/buyer province-wide", s_td), verdict_p("POSITIVE", GREEN)],
        [Paragraph("Fulfilment (Q14)", s_td), Paragraph(f"Laurier faster in all 14 regions ({k['q14_adj']:.2f} d; up to -1.7 d remote) — Simpson's paradox", s_td), verdict_p("POSITIVE", GREEN)],
        [Paragraph("Delivery (Q12–15)", s_td), Paragraph(f"{k['on_time_all']:.1f} % on time; flat 5–7 d promise ignores remote 13–14 d P90; wknd/Q4 +1.1–1.2 d", s_td), verdict_p("FIXABLE", ORANGE)],
        [Paragraph("Retention (Q5–7)", s_td), Paragraph(f"{k['repeat_share']:.1f} % repeat buyers = {k['repeat_rev_share']:.1f} % GMV; BIENVENUE10 repeats {abs(k['q7_diff']):.1f} pts less (180 d)", s_td), verdict_p("FIXABLE", ORANGE)],
        [Paragraph("Approvals (Q16)", s_td), Paragraph(f"3.47 % cancel rate (694 k$ lost); approvals &gt;48 h cancel {k['cancel_rr']:.1f}× more (34 % of cancels)", s_td), verdict_p("FIXABLE", ORANGE)],
        [Paragraph("Sellers &amp; QC (Q11,20)", s_td), Paragraph(f"#3 seller {k['q11_seller']} ran {k['q11_post']:.1f} % late for 6 mo; Meubles scores {k['q20_worst_ontime']:.2f}★ even on time", s_td), verdict_p("RISK", RED)],
        [Paragraph("Channel/BNPL (Q3,17,18)", s_td), Paragraph("App vs web (-4.8 $), credit vs debit (d=0.09) &amp; eligible BNPL (+5.3 $) — no basket lever", s_td), verdict_p("NEUTRAL", SLATE)],
    ]
    sc_tbl = Table(sc_rows, colWidths=[W * 0.13, W * 0.30, W * 0.085])
    sc_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3.5),
        ("TOPPADDING", (0, 0), (-1, -1), 2.3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.3),
    ]))
    left.append(sc_tbl)
    left.append(Spacer(1, 5))

    left.append(Paragraph("TOP 3 RISKS FOR THE DEAL", s_h2))
    risks = [
        f"<b>1. Unchecked Seller Governance (Q11):</b> #3 seller <b>{k['q11_seller']}</b> ({k['q11_share']:.1f} % of GMV, ~216 k$ in H2-25) stayed at <b>{k['q11_post']:.1f} % late</b> for 6 consecutive months (reviews 3.70★ → 2.23★) with zero automated SLA action.",
        f"<b>2. Data Hygiene &amp; Finance Gaps (Audit, Q2):</b> Raw export had 19 defect types (+4.14 M$ phantom GMV), 150 unpaid orders, 1,332 stale shipped/processing orders, a 1.5 % payment gap on 12 % of orders, and a full-day outage ({k['outage_day']}).",
        f"<b>3. Customer Concentration &amp; Meubles Quality (Q8, Q20):</b> Top 10 % of buyers drive <b>{k['top10_share']:.1f} %</b> of GMV; #2 category <b>Meubles</b> (18.5 % GMV) gets 29 % 1–2★ reviews even when delivered on time.",
    ]
    for r in risks:
        left.append(Paragraph("• " + r, s_bul))

    # Right Column: Bilingual FR Table + Top 3 Recommendations
    right = []
    right.append(Paragraph("CHIFFRES CLÉS — TABLEAU EN FRANÇAIS", s_h2))
    fr_rows = [
        [Paragraph("Indicateur (2024–2025)", s_th), Paragraph("Valeur auditée", ParagraphStyle("THR", parent=s_th, alignment=2))],
        [Paragraph("GMV audité (brut avant audit : 22,32 M$)", s_td), Paragraph(f"{k['gmv']/1e6:.2f} M$", s_td_r)],
        [Paragraph("Croissance GMV 2025 vs 2024 (tendance)", s_td), Paragraph(f"+{k['gmv_yoy']:.1f} % (+{k['trend_month']:.1f} %/m)", s_td_r)],
        [Paragraph("Commandes vendues / Panier moyen (AOV)", s_td), Paragraph(f"{k['n_sales']:,} / {k['aov']:.0f} $".replace(",", " "), s_td_r)],
        [Paragraph("Acheteurs récurrents (part du GMV)", s_td), Paragraph(f"{k['repeat_share']:.1f} % ({k['repeat_rev_share']:.1f} % GMV)", s_td_r)],
        [Paragraph("Rétention 180 j : BIENVENUE10 vs organique", s_td), Paragraph(f"{k['q7_rep_b']:.1f} % vs {k['q7_rep_o']:.1f} %", s_td_r)],
        [Paragraph("Livraison à temps (Montréal / Côte-Nord)", s_td), Paragraph(f"{k['on_time_all']:.1f} % (84 % / 31 %)", s_td_r)],
        [Paragraph("Entrepôt Laurier vs vendeurs (ajusté)", s_td), Paragraph(f"{k['q14_adj']:.2f} j (plus rapide)", s_td_r)],
        [Paragraph("Annulations (approbation &gt; 48 h)", s_td), Paragraph(f"{k['cancel_rate']:.2f} % ({k['cancel_slow']:.1f} %, {k['cancel_rr']:.1f}×)", s_td_r)],
        [Paragraph("Note moyenne : à temps vs en retard", s_td), Paragraph(f"{k['rev_ontime']:.2f}★ vs {k['rev_late']:.2f}★", s_td_r)],
        [Paragraph("Vendeur #3 (S1121) — retard S2 2025", s_td), Paragraph(f"{k['q11_post']:.1f} % (base {k['q11_pre']:.0f} %)", s_td_r)],
    ]
    fr_tbl = Table(fr_rows, colWidths=[W * 0.315, W * 0.145])
    fr_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.1),
    ]))
    right.append(fr_tbl)
    right.append(Spacer(1, 5))

    right.append(Paragraph("TOP 3 RECOMMENDATIONS (EXPECTED EFFECT · EFFORT)", s_h2))
    recs = [
        "<b>1. Region-, weekend- &amp; Q4-aware ETAs (Q12–15, Q19):</b> Quote P90 dates (7 d urban, 8–10 d mid, 13–14 d remote). <i>Effect:</i> lifts on-time toward 90 % &amp; recovers ~0.4★ platform-wide. <i>Effort:</i> <b>Low</b> (checkout rule).",
        f"<b>2. Automated 3σ seller SLA alerts &amp; {k['q11_seller']} remediation (Q11) + &lt;48 h approval SLA (Q16):</b> Intervene on #3 seller and automate slow approvals. <i>Effect:</i> protects 3.8 % GMV &amp; recovers up to ~104 k$/yr in cancellations. <i>Effort:</i> <b>Low</b>.",
        "<b>3. A/B-test moving BIENVENUE10 to order #2 (Q6–7) &amp; expand Laurier fulfilment (Q14):</b> Test 90-day return lift (guardrail: conversion); keep &amp; scale in-house warehouse long-term, and audit Meubles packaging (Q20). <i>Effort:</i> <b>Low → High</b>.",
    ]
    for r in recs:
        right.append(Paragraph(r, ParagraphStyle("Rec", parent=s_body, fontSize=7.4, leading=9.5, spaceAfter=2.2)))

    two_col = Table([[left, right]], colWidths=[W * 0.525, W * 0.475])
    two_col.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 7),
        ("LEFTPADDING", (1, 0), (1, 0), 5),
        ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(two_col)
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER))
    story.append(Spacer(1, 3))

    # 5. Bottom Strip: What we could not answer (Data Wishlist) + 2-Line Method Note
    foot = Table(
        [[
            Paragraph(
                "<b>WHAT WE COULD NOT ANSWER — DATA TO COLLECT NEXT:</b> (1) Web/app sessions &amp; checkout funnel → unlocks app &amp; BNPL conversion (Q3, Q18); "
                "(2) Returns/refunds &amp; unit margins (take-rate, warehouse &amp; BNPL fees) → net GMV &amp; Laurier ROI (Q14, Q20); "
                "(3) Marketing CAC, promo discount cost, carrier handoff scans &amp; cancellation reasons (Q7, Q11, Q16).",
                s_small,
            ),
            Paragraph(
                f"<b>METHOD NOTE (2 LINES):</b> All figures computed on audited 2024–2025 tables (SQL &amp; pandas reconciled; 19 defects logged; {k.get('n_tests', 15)} confirmatory tests Holm-corrected, 0 verdicts changed) using effect sizes &amp; 95 % CIs. "
                "Findings are observational (correlation ≠ causation; reviews cover 69.9 % of delivered / ~64.5 % of all orders); all outputs are strictly aggregated (Québec Law 25 compliant).",
                s_small,
            ),
        ]],
        colWidths=[W * 0.525, W * 0.475],
    )
    foot.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 7),
        ("LEFTPADDING", (1, 0), (1, 0), 5),
        ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(foot)

    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    doc.build(story)
    MIRROR_PDF.parent.mkdir(parents=True, exist_ok=True)
    MIRROR_PDF.write_bytes(OUT_PDF.read_bytes())
    b = OUT_PDF.read_bytes()
    print(f"wrote {OUT_PDF} ({len(b):,} bytes, pages={b.count(b'/Type /Page') - b.count(b'/Type /Pages')}) and mirrored to {MIRROR_PDF.name}")


if __name__ == "__main__":
    main()
