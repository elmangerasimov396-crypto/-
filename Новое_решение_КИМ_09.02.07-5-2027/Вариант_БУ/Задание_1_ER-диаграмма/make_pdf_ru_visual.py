# -*- coding: utf-8 -*-
"""Визуальная русская версия ER-диаграммы (PDF, A3 альбомно).

Переделка приложенного draw.io-PDF: те же русские названия таблиц и полей
(типы INT/STR/NUM, подписи 1:М) и та же идея цветов (справочники слева —
жёлтые шапки, остальные — бирюзовые; ссылки на единицы — пунктиром),
но аккуратная сеточная расстановка из make_er.py: блоки выровнены,
линии идут по промежуткам между колонками и не пересекают таблицы.

Запуск:  python make_pdf_ru_visual.py        (требуется пакет reportlab)
Результат: ER-диаграмма-RU-visual.pdf
"""
import math
import os

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas

import make_er as er
import make_pdf as mp  # шрифты, шкала и помощники X/Y/S

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ER-диаграмма-RU-visual.pdf")

X, Y, S = mp.X, mp.Y, mp.S

# Справочники слева (жёлтая группа у автора), остальные — бирюзовая.
YELLOW_KEYS = {"meas", "nom", "price", "partner"}
TEAL = HexColor("#0f766e")
ORANGE = HexColor("#ea580c")
BLACK = HexColor("#111827")
GREY = HexColor("#6b7280")


def group_colors(key):
    if key in YELLOW_KEYS:
        return HexColor("#fef3c7"), HexColor("#d97706")  # заливка шапки, рамка
    return HexColor("#ccfbf1"), TEAL


def arrow_head(pdf, tip, prev, color):
    """Маленький наконечник-стрелка на конце связи (по направлению отрезка)."""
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
    pdf.setTitle("ER-диаграмма (русская версия, визуальная) — КИМ 09.02.07-5-2027")

    # Белый лист.
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.rect(0, 0, mp.PAGE_W, mp.PAGE_H, stroke=0, fill=1)

    # Линии связей (под блоками): сплошные бирюзовые, единицы — оранжевый пунктир.
    for _label, (_color, dash), pts in er.RU_ROUTES:
        color = ORANGE if dash else TEAL
        pdf.setStrokeColor(color)
        pdf.setLineWidth(S(1.5))
        pdf.setDash(6, 4) if dash else pdf.setDash()
        path = pdf.beginPath()
        path.moveTo(X(pts[0][0]), Y(pts[0][1]))
        for x, y in pts[1:]:
            path.lineTo(X(x), Y(y))
        pdf.drawPath(path, stroke=1, fill=0)
        arrow_head(pdf, pts[-1], pts[-2], color)
        pdf.setFillColor(color)
        pdf.circle(X(pts[0][0]), Y(pts[0][1]), S(3), stroke=0, fill=1)
    pdf.setDash()

    # Блоки таблиц.
    for e in er.RU_ENTITIES:
        head_fill, border = group_colors(e.key)
        y0 = e.y + er.TITLE_SHIFT
        h = er.height_of(e)
        top = Y(y0)
        pdf.setFillColor(HexColor("#ffffff"))
        pdf.setStrokeColor(border)
        pdf.setLineWidth(S(1.4))
        pdf.roundRect(X(e.x), top - S(h), S(e.w), S(h), S(8), stroke=1, fill=1)
        # Шапка: заливка на всю ширину, скругление только сверху.
        pdf.setFillColor(head_fill)
        pdf.roundRect(X(e.x), top - S(er.HEAD_H), S(e.w), S(er.HEAD_H), S(8), stroke=0, fill=1)
        pdf.rect(X(e.x), top - S(er.HEAD_H / 2), S(e.w), S(er.HEAD_H / 2), stroke=0, fill=1)
        # Название по центру, как в приложенном варианте.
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

    # Подписи связей поверх блоков (позиции — из make_er.label_positions).
    for (label, (_color, dash), _pts), pos in zip(er.RU_ROUTES, er.label_positions(er.RU_ROUTES)):
        if pos is None:
            continue
        mx, my = pos
        color = ORANGE if dash else TEAL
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
    print("СОЗДАНО:", OUT, os.path.getsize(OUT))


if __name__ == "__main__":
    build()
