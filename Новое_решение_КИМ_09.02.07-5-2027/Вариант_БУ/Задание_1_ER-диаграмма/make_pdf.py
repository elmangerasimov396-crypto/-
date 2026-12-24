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
pdf.setFillColor(GREY)
pdf.setFont(SANS, S(12))
pdf.drawString(X(30), Y(54), er.TITLE_SUB)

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

# Блоки сущностей
for e in er.ENTITIES:
    y0 = e.y + er.TITLE_SHIFT
    h = er.height_of(e)
    top = Y(y0)
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.setStrokeColor(BORDER)
    pdf.setLineWidth(S(1.6))
    pdf.roundRect(X(e.x), top - S(h), S(e.w), S(h), S(6), stroke=1, fill=1)
    # Шапка блока: скругление только сверху.
    pdf.setFillColor(NAVY)
    pdf.setStrokeColor(NAVY)
    pdf.roundRect(X(e.x), top - S(er.HEAD_H), S(e.w), S(er.HEAD_H), S(6), stroke=1, fill=1)
    pdf.rect(X(e.x), top - S(er.HEAD_H), S(e.w), S(er.HEAD_H / 2), stroke=0, fill=1)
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
            pdf.setFillColor(col)
            pdf.setFont(SANS_B, S(9.5))
            pdf.drawRightString(X(e.x + e.w - 8), Y(fy + 17), mark)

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

# Легенда
lx, ly, lw, lh = er.LEGEND
pdf.setFillColor(LEGEND_BG)
pdf.setStrokeColor(LEGEND_LINE)
pdf.setLineWidth(S(1))
pdf.roundRect(X(lx), Y(ly + lh), S(lw), S(lh), S(5), stroke=1, fill=1)
pdf.setFillColor(c)
pdf.setFont(SANS_B, S(11))
pdf.drawString(X(lx + 10), Y(ly + 16), "Обозначения")
pdf.setFillColor(HexColor(er.PK_RED))
pdf.setFont(SANS, S(10.5))
pdf.drawString(X(lx + 10), Y(ly + 32), "PK — первичный ключ")
pdf.setFillColor(HexColor(er.FK_GREEN))
pdf.drawString(X(lx + 150), Y(ly + 32), "FK — внешний ключ")
pdf.setFillColor(GREY)
pdf.setFont(SANS, S(10))
pdf.drawString(X(lx + 10), Y(ly + 48), "Серые пунктирные линии — связи по единицам измерения.")

# Подвал справа внизу.
pdf.setFillColor(HexColor("#94a3b8"))
pdf.setFont(SANS, S(10.5))
pdf.drawRightString(X(er.CANVAS_W - 30), Y(er.CANVAS_TOP - 22),
                    "КИМ 09.02.07-5-2027 · вариант БУ · ПМ.02 (ИТС-31)")

pdf.showPage()
pdf.save()
print("СОЗДАНО:", PDF_OUT, os.path.getsize(PDF_OUT))
