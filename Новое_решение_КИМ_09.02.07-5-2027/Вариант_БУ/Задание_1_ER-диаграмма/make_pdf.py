# -*- coding: utf-8 -*-
"""Печатная версия ER-диаграммы (PDF, A3 альбомно) по данным из make_er.py.

Запуск:  python make_pdf.py        (требуется пакет reportlab)
"""
import os

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

import make_er as er

# Кириллические шрифты: DejaVu (Linux) или Liberation (другие системы).
_FONT_CANDIDATES = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"),
]
SANS, SANS_B, MONO, MONO_B = "Helvetica", "Helvetica-Bold", "Courier", "Courier-Bold"
for _reg, _bold, _mono, _mono_b in _FONT_CANDIDATES:
    if os.path.exists(_reg):
        pdfmetrics.registerFont(TTFont("ER2Sans", _reg))
        pdfmetrics.registerFont(TTFont("ER2Sans-Bold", _bold))
        pdfmetrics.registerFont(TTFont("ER2Mono", _mono))
        pdfmetrics.registerFont(TTFont("ER2Mono-Bold", _mono_b))
        SANS, SANS_B, MONO, MONO_B = "ER2Sans", "ER2Sans-Bold", "ER2Mono", "ER2Mono-Bold"
        break

HERE = os.path.dirname(os.path.abspath(__file__))
PDF_OUT = os.path.join(HERE, "ER-диаграмма.pdf")

PAGE_W, PAGE_H = landscape(A3)
MARGIN = 28.35  # 10 мм в пунктах
SCALE = min((PAGE_W - 2 * MARGIN) / er.CANVAS_W, (PAGE_H - 2 * MARGIN) / er.CANVAS_TOP)


def X(x):
    return MARGIN + x * SCALE


def Y(y):
    return PAGE_H - MARGIN - y * SCALE


def S(v):
    return v * SCALE


c = HexColor("#0f172a")
GREY = HexColor("#475569")
NAVY = HexColor("#1e3a8a")
BORDER = HexColor("#334155")
ROW_ALT = HexColor("#f1f5f9")
LEGEND_BG = HexColor("#f8fafc")
LEGEND_LINE = HexColor("#cbd5e1")

pdf = canvas.Canvas(PDF_OUT, pagesize=landscape(A3))
pdf.setTitle("ER-диаграмма — КИМ 09.02.07-5-2027")

# Светлый фон с редкой сеткой точек — как подложка в HTML-версии.
pdf.setFillColor(HexColor("#f8fafc"))
pdf.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
pdf.setFillColor(HexColor("#dbe4f0"))
_gx = 14
while _gx < er.CANVAS_W:
    _gy = 28
    while _gy < er.CANVAS_TOP:
        pdf.circle(X(_gx), Y(_gy), S(1.3), stroke=0, fill=1)
        _gy += 28
    _gx += 28

# Верхняя полоса-градиент (две половины) и подчёркивание — как в HTML-версии.
pdf.setFillColor(HexColor("#2563eb"))
pdf.rect(0, PAGE_H - S(10), PAGE_W / 2, S(10), stroke=0, fill=1)
pdf.setFillColor(HexColor("#7c3aed"))
pdf.rect(PAGE_W / 2, PAGE_H - S(10), PAGE_W / 2, S(10), stroke=0, fill=1)

# Заголовки
pdf.setFillColor(c)
pdf.setFont(SANS_B, S(24))
pdf.drawString(X(30), Y(26), er.TITLE_MAIN)
pdf.setFillColor(HexColor("#2563eb"))
pdf.roundRect(X(30), Y(42), S(120), S(4), S(2), stroke=0, fill=1)

# Линии связей (под блоками)
for _label, (color, dash), pts in er.ROUTES:
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(S(1.8))
    pdf.setDash(5, 4) if dash else pdf.setDash()
    path = pdf.beginPath()
    path.moveTo(X(pts[0][0]), Y(pts[0][1]))
    for x, y in pts[1:]:
        path.lineTo(X(x), Y(y))
    pdf.drawPath(path, stroke=1, fill=0)
pdf.setDash()

def _lerp_hex(a, b, f):
    ca = tuple(int(a[i:i + 2], 16) for i in (1, 3, 5))
    cb = tuple(int(b[i:i + 2], 16) for i in (1, 3, 5))
    return HexColor("#%02x%02x%02x" % tuple(round(x + (y - x) * f) for x, y in zip(ca, cb)))


def _gradient_header(x, top, w, hh):
    """Шапка таблицы: горизонтальный градиент синий → фиолетовый внутри скруглённой формы."""
    pdf.saveState()
    clip = pdf.beginPath()
    clip.roundRect(x, top - hh, w, hh, S(9))
    pdf.clipPath(clip, stroke=0, fill=0)
    steps = 28
    for i in range(steps):
        f = i / (steps - 1)
        # три точки градиента: #1e3a8a -> #2563eb -> #7c3aed
        col = _lerp_hex("#1e3a8a", "#2563eb", f * 2) if f < 0.55 else _lerp_hex("#2563eb", "#7c3aed", (f - 0.55) / 0.45)
        pdf.setFillColor(col)
        pdf.rect(x + w * i / steps, top - hh, w / steps + 0.6, hh, stroke=0, fill=1)
    pdf.restoreState()
    # Нижняя половина шапки — тем же градиентом, но без скругления углов.
    for i in range(steps):
        f = i / (steps - 1)
        col = _lerp_hex("#1e3a8a", "#2563eb", f * 2) if f < 0.55 else _lerp_hex("#2563eb", "#7c3aed", (f - 0.55) / 0.45)
        pdf.setFillColor(col)
        pdf.rect(x + w * i / steps, top - hh, w / steps + 0.6, hh / 2, stroke=0, fill=1)


# Блоки сущностей
for e in er.ENTITIES:
    y0 = e.y + er.TITLE_SHIFT
    h = er.height_of(e)
    top = Y(y0)
    # Мягкая тень под блоком.
    pdf.saveState()
    pdf.setFillAlpha(0.35)
    pdf.setFillColor(HexColor("#94a3b8"))
    pdf.setStrokeColor(HexColor("#94a3b8"))
    pdf.roundRect(X(e.x) + S(3), top - S(h) - S(5), S(e.w), S(h), S(9), stroke=0, fill=1)
    pdf.restoreState()
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.setStrokeColor(HexColor("#cbd5e1"))
    pdf.setLineWidth(S(1.4))
    pdf.roundRect(X(e.x), top - S(h), S(e.w), S(h), S(9), stroke=1, fill=1)
    # Шапка блока: градиент, скругление только сверху (низNow перекрыт телом).
    _gradient_header(X(e.x), top, S(e.w), S(er.HEAD_H))
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.setFont(SANS_B, S(12.5))
    pdf.drawString(X(e.x + 8), Y(y0 + 24), e.title)
    for i, (name, ftype, mark) in enumerate(e.fields):
        fy = y0 + er.HEAD_H + i * er.ROW_H
        if i % 2 == 1:
            pdf.setFillColor(ROW_ALT)
            pdf.rect(X(e.x + 1), Y(fy + er.ROW_H), S(e.w - 2), S(er.ROW_H), stroke=0, fill=1)
        col = HexColor(er.PK_RED if mark == "PK" else er.FK_GREEN if mark == "FK" else "#0f172a")
        pdf.setFillColor(col)
        pdf.setFont(MONO_B if mark else MONO, S(11.5))
        pdf.drawString(X(e.x + 8), Y(fy + 17), name)
        pdf.setFillColor(GREY)
        pdf.setFont(MONO, S(10.5))
        pdf.drawString(X(e.x + 162), Y(fy + 17), ftype)
        if mark:
            # Пометка ключа — маленькой пилюлей на правом краю строки.
            pdf.setFillColor(HexColor("#fee2e2" if mark == "PK" else "#d1fae5"))
            pdf.roundRect(X(e.x + e.w - 34), Y(fy) - S(er.ROW_H) + S(4), S(26), S(17), S(8.5), stroke=0, fill=1)
            pdf.setFillColor(col)
            pdf.setFont(SANS_B, S(9.5))
            pdf.drawCentredString(X(e.x + e.w - 21), Y(fy + 17), mark)

# Точки концов и подписи связей (поверх блоков)
for label, (color, _dash), pts in er.ROUTES:
    pdf.setFillColor(HexColor(color))
    for x, y in (pts[0], pts[-1]):
        pdf.circle(X(x), Y(y), S(3.2), stroke=0, fill=1)
    if pts[0][0] <= 30:
        continue  # как в make_er.py: не закрываем поля meas_units подписями
    (x1, y1), (x2, y2) = pts[0], pts[1]
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    w = 8 * len(label) + 6
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.roundRect(X(mx - 3), Y(my + 3), S(w), S(15), S(3), stroke=0, fill=1)
    pdf.setFillColor(HexColor(color))
    pdf.setFont(SANS, S(10))
    pdf.drawString(X(mx), Y(my + 10), label)

pdf.showPage()
pdf.save()
print("СОЗДАНО:", PDF_OUT, os.path.getsize(PDF_OUT))
