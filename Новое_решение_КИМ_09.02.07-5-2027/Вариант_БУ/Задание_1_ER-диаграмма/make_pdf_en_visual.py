# -*- coding: utf-8 -*-
"""English visual version of the ER diagram (PDF, A3 landscape).

Same visual design as the Russian visual version
(ER-диаграмма-RU-visual.pdf): yellow headers for the reference tables
on the left, mint headers for the rest, orange dashed lines for unit
links, centred titles — but with the English table/field names from
make_er.py. The tidy grid layout and line routes are shared with the
other versions; unit links (routes 0, 1, 14, 15, 16) are dashed here,
mirroring the Russian visual version.

Run:  python make_pdf_en_visual.py        (requires reportlab)
Output: ER-diagram-visual.pdf
"""
import math
import os

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas

import make_er as er
import make_pdf as mp  # fonts, scale and X/Y/S helpers

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ER-diagram-visual.pdf")

X, Y, S = mp.X, mp.Y, mp.S

YELLOW_KEYS = {"meas", "nom", "price", "partner"}
TEAL = HexColor("#0f766e")
ORANGE = HexColor("#ea580c")
BLACK = HexColor("#111827")
GREY = HexColor("#6b7280")

# Unit links are dashed (like in the Russian visual version);
# route 3 is the "finished item" link, labelled explicitly.
DASHED_IDX = {0, 1, 14, 15, 16}
LABEL_OVERRIDES = {3: "1:N (finished)"}
ROUTES = [
    (LABEL_OVERRIDES.get(i, label), i in DASHED_IDX, pts)
    for i, (label, (_color, _dash), pts) in enumerate(er.ROUTES)
]


def group_colors(key):
    if key in YELLOW_KEYS:
        return HexColor("#fef3c7"), HexColor("#d97706")  # header fill, border
    return HexColor("#ccfbf1"), TEAL


def arrow_head(pdf, tip, prev, color):
    """Small arrow head at the end of a link, along the last segment."""
    dx, dy = tip[0] - prev[0], tip[1] - prev[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    base = (tip[0] - ux * S(11), tip[1] - uy * S(11))
    p = pdf.beginPath()
    p.moveTo(X(tip[0]), Y(tip[1]))
    p.lineTo(X(base[0] + px * 4.5), Y(base[1] + py * 4.5))
    p.lineTo(X(base[0] - px * 4.5), Y(base[1] - py * 4.5))
    p.close()
    pdf.setFillColor(color)
    pdf.setStrokeColor(color)
    pdf.drawPath(p, stroke=0, fill=1)


def build():
    pdf = canvas.Canvas(OUT, pagesize=landscape(A3))
    pdf.setTitle("ER diagram (English visual version) — KIM 09.02.07-5-2027")

    # White page.
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.rect(0, 0, mp.PAGE_W, mp.PAGE_H, stroke=0, fill=1)

    # Link lines (under the blocks): solid teal, unit links orange dashed.
    for _label, dashed, pts in ROUTES:
        color = ORANGE if dashed else TEAL
        pdf.setStrokeColor(color)
        pdf.setLineWidth(S(1.5))
        pdf.setDash(6, 4) if dashed else pdf.setDash()
        path = pdf.beginPath()
        path.moveTo(X(pts[0][0]), Y(pts[0][1]))
        for x, y in pts[1:]:
            path.lineTo(X(x), Y(y))
        pdf.drawPath(path, stroke=1, fill=0)
        arrow_head(pdf, pts[-1], pts[-2], color)
        pdf.setFillColor(color)
        pdf.circle(X(pts[0][0]), Y(pts[0][1]), S(3), stroke=0, fill=1)
    pdf.setDash()

    # Table blocks.
    for e in er.ENTITIES:
        head_fill, border = group_colors(e.key)
        y0 = e.y + er.TITLE_SHIFT
        h = er.height_of(e)
        top = Y(y0)
        pdf.setFillColor(HexColor("#ffffff"))
        pdf.setStrokeColor(border)
        pdf.setLineWidth(S(1.4))
        pdf.roundRect(X(e.x), top - S(h), S(e.w), S(h), S(8), stroke=1, fill=1)
        # Header fill over the whole width, rounded corners on top only.
        pdf.setFillColor(head_fill)
        pdf.roundRect(X(e.x), top - S(er.HEAD_H), S(e.w), S(er.HEAD_H), S(8), stroke=0, fill=1)
        pdf.rect(X(e.x), top - S(er.HEAD_H / 2), S(e.w), S(er.HEAD_H / 2), stroke=0, fill=1)
        # Centred title, as in the Russian visual version.
        pdf.setFillColor(BLACK)
        pdf.setFont(mp.SANS_B, S(12.5))
        pdf.drawCentredString(X(e.x + e.w / 2), Y(y0 + 24), e.title)
        pdf.setStrokeColor(border)
        pdf.line(X(e.x), Y(y0 + er.HEAD_H), X(e.x + e.w), Y(y0 + er.HEAD_H))
        for i, (name, ftype, mark) in enumerate(e.fields):
            fy = y0 + er.HEAD_H + i * er.ROW_H
            if i % 2 == 1:
                pdf.setFillColor(HexColor("#f8fafc"))
                pdf.rect(X(e.x + 1), Y(fy + er.ROW_H), S(e.w - 2), S(er.ROW_H), stroke=0, fill=1)
            pdf.setFillColor(BLACK)
            pdf.setFont(mp.MONO_B if mark else mp.MONO, S(11.5))
            pdf.drawString(X(e.x + 8), Y(fy + 17), name)
            pdf.setFillColor(GREY)
            pdf.setFont(mp.MONO, S(10.5))
            pdf.drawString(X(e.x + er.type_dx(e)), Y(fy + 17), ftype)
            if mark:
                bg, fg = (HexColor("#ffe4e6"), HexColor("#be123c")) if mark == "PK" \
                    else (HexColor("#dcfce7"), HexColor("#15803d"))
                pdf.setFillColor(bg)
                pdf.roundRect(X(e.x + e.w - 34), Y(fy) - S(er.ROW_H) + S(4),
                              S(26), S(17), S(8.5), stroke=0, fill=1)
                pdf.setFillColor(fg)
                pdf.setFont(mp.SANS_B, S(9.5))
                pdf.drawCentredString(X(e.x + e.w - 21), Y(fy + 17), mark)

    # Link labels over the blocks (positions from make_er.label_positions).
    label_routes = [(label, ("#000000", "5,4" if dashed else ""), pts)
                    for label, dashed, pts in ROUTES]
    for (label, dashed, _pts), pos in zip(ROUTES, er.label_positions(label_routes)):
        if pos is None:
            continue
        mx, my = pos
        color = ORANGE if dashed else TEAL
        w = pdf.stringWidth(label, mp.SANS, S(10)) + S(9)
        pdf.saveState()
        pdf.setFillAlpha(0.92)
        pdf.setFillColor(HexColor("#ffffff"))
        pdf.roundRect(X(mx - 3), Y(my + 3), w, S(15), S(3), stroke=0, fill=1)
        pdf.restoreState()
        pdf.setFillColor(color)
        pdf.setFont(mp.SANS, S(10))
        pdf.drawString(X(mx), Y(my + 10), label)

    pdf.showPage()
    pdf.save()
    print("CREATED:", OUT, os.path.getsize(OUT))


if __name__ == "__main__":
    build()
