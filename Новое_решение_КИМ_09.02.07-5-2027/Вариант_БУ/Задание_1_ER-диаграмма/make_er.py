# -*- coding: utf-8 -*-
"""Сборка ER-диаграммы в HTML (SVG): сущности, поля и связи «один ко многим».

Запуск:  python make_er.py
Результат рядом с файлом: ER-диаграмма.html.
Печатная версия собирается скриптом make_pdf.py (нужен reportlab).
"""
import os
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
HTML_OUT = os.path.join(HERE, "ER-диаграмма.html")

# --- геометрия холста и оформление (не меняются) ---
CANVAS_W, CANVAS_TOP = 1660, 1080
TITLE_SHIFT = 70          # сдвиг блоков вниз относительно строк заголовка
HEAD_H, ROW_H = 38, 25    # высоты шапки таблицы и строки поля
INK_BLUE, INK_GREY = "#2563eb", "#94a3b8"
PK_RED, FK_GREEN = "#b91c1c", "#047857"

Entity = namedtuple("Entity", "key title x y w fields")

ENTITIES = [
    Entity("meas", "meas_units — единицы измерения", 30, 40, 320, [
        ("unit_id", "INTEGER", "PK"), ("unit_name", "TEXT", "")]),
    Entity("nom", "nomenclature — номенклатура", 30, 200, 350, [
        ("item_id", "INTEGER", "PK"), ("item_code", "TEXT", ""),
        ("item_name", "TEXT", ""), ("item_kind", "TEXT", ""),
        ("base_unit_id", "INTEGER", "FK"), ("prod_code", "TEXT", "")]),
    Entity("price", "item_prices — цены номенклатуры", 30, 460, 330, [
        ("price_id", "INTEGER", "PK"), ("priced_item_id", "INTEGER", "FK"),
        ("unit_price", "REAL", ""), ("currency_code", "TEXT", ""),
        ("effective_from", "TEXT", "")]),
    Entity("partner", "business_partners — контрагенты", 30, 700, 350, [
        ("partner_id", "INTEGER", "PK"), ("source_ref", "TEXT", ""),
        ("partner_name", "TEXT", ""), ("tax_no", "TEXT", ""),
        ("address_text", "TEXT", ""), ("phone_text", "TEXT", ""),
        ("partner_type", "TEXT", "")]),
    Entity("comp", "product_composition — состав изделия", 440, 40, 380, [
        ("line_id", "INTEGER", "PK"), ("finished_item_id", "INTEGER", "FK"),
        ("line_kind", "TEXT", ""), ("component_item_id", "INTEGER", "FK"),
        ("norm_qty", "REAL", ""), ("norm_unit_id", "INTEGER", "FK"),
        ("time_norm", "REAL", "")]),
    Entity("buyer", "buyer_orders — заказы покупателей", 440, 340, 350, [
        ("order_id", "INTEGER", "PK"), ("order_no", "TEXT", ""),
        ("placed_on", "TEXT", ""), ("executor_partner_id", "INTEGER", "FK"),
        ("buyer_partner_id", "INTEGER", "FK"), ("doc_total", "REAL", "")]),
    Entity("work", "work_orders — заказы на производство", 440, 620, 360, [
        ("work_order_id", "INTEGER", "PK"), ("work_no", "TEXT", ""),
        ("start_date", "TEXT", ""), ("shop_name", "TEXT", ""),
        ("manufactured_item_id", "INTEGER", "FK"), ("planned_qty", "REAL", ""),
        ("planned_unit_id", "INTEGER", "FK")]),
    Entity("mat", "work_order_materials — материалы работ", 850, 40, 360, [
        ("need_id", "INTEGER", "PK"), ("work_order_ref", "INTEGER", "FK"),
        ("material_item_id", "INTEGER", "FK"), ("needed_qty", "REAL", ""),
        ("need_unit_id", "INTEGER", "FK")]),
    Entity("ops", "work_order_operations — операции работ", 850, 300, 360, [
        ("op_line_id", "INTEGER", "PK"), ("work_order_ref", "INTEGER", "FK"),
        ("operation_item_id", "INTEGER", "FK"), ("op_qty", "REAL", ""),
        ("op_unit_id", "INTEGER", "FK")]),
    Entity("lines", "buyer_order_lines — строки заказа", 850, 560, 370, [
        ("line_id", "INTEGER", "PK"), ("buyer_order_id", "INTEGER", "FK"),
        ("ordered_item_id", "INTEGER", "FK"), ("ordered_qty", "REAL", ""),
        ("sale_price", "REAL", ""), ("discount_amt", "REAL", ""),
        ("line_total", "REAL", "")]),
]
BY_KEY = {e.key: e for e in ENTITIES}


def height_of(ent):
    return HEAD_H + ROW_H * len(ent.fields) + 8


def row_y(key, idx):
    """Абсолютная Y строки поля idx (середина строки)."""
    return BY_KEY[key].y + TITLE_SHIFT + HEAD_H + idx * ROW_H + ROW_H // 2


def right_edge(key, idx):
    e = BY_KEY[key]
    return (e.x + e.w, row_y(key, idx))


def left_edge(key, idx):
    return (BY_KEY[key].x, row_y(key, idx))


BLUE, DASHED = (INK_BLUE, ""), (INK_GREY, "5,4")
# Один кортеж на связь: подпись, (цвет, пунктир), ломаная из точек излома.
# Вертикальные участки идут по «каналам» в промежутках между колонками блоков.
ROUTES = [
    ("1:N", BLUE, [right_edge("meas", 0), (390, row_y("meas", 0)),
                   (390, row_y("nom", 4)), right_edge("nom", 4)]),
    ("1:N", BLUE, [right_edge("meas", 1), (402, row_y("meas", 1)),
                   (402, row_y("comp", 5)), left_edge("comp", 5)]),
    ("1:N", BLUE, [right_edge("nom", 2), (414, row_y("nom", 2)),
                   (414, row_y("price", 1)), right_edge("price", 1)]),
    ("1:N", BLUE, [right_edge("nom", 0), (426, row_y("nom", 0)),
                   (426, row_y("comp", 1)), left_edge("comp", 1)]),
    ("1:N (component)", BLUE, [right_edge("nom", 1), (390, row_y("nom", 1)),
                               (390, row_y("comp", 3)), left_edge("comp", 3)]),
    ("1:N", BLUE, [right_edge("partner", 0), (402, row_y("partner", 0)),
                   (402, row_y("buyer", 3)), left_edge("buyer", 3)]),
    ("1:N", BLUE, [right_edge("partner", 1), (414, row_y("partner", 1)),
                   (414, row_y("buyer", 4)), left_edge("buyer", 4)]),
    ("1:N", BLUE, [right_edge("buyer", 0), (832, row_y("buyer", 0)),
                   (832, row_y("lines", 1)), left_edge("lines", 1)]),
    ("1:N", BLUE, [right_edge("nom", 4), (390, row_y("nom", 4)), (390, 1022),
                   (838, 1022), (838, row_y("lines", 2)), left_edge("lines", 2)]),
    ("1:N", BLUE, [right_edge("nom", 3), (426, row_y("nom", 3)),
                   (426, row_y("work", 4)), left_edge("work", 4)]),
    ("1:N", BLUE, [right_edge("nom", 5), (426, row_y("nom", 5)), (426, 92),
                   (838, 92), (838, row_y("mat", 2)), left_edge("mat", 2)]),
    ("1:N", BLUE, [right_edge("nom", 3), (414, row_y("nom", 3)), (414, 1040),
                   (826, 1040), (826, row_y("ops", 2)), left_edge("ops", 2)]),
    ("1:N", BLUE, [right_edge("work", 0), (838, row_y("work", 0)),
                   (838, row_y("mat", 1)), left_edge("mat", 1)]),
    ("1:N", BLUE, [right_edge("work", 1), (826, row_y("work", 1)),
                   (826, row_y("ops", 1)), left_edge("ops", 1)]),
    # Связи по единицам измерения показаны серым пунктиром (как в легенде).
    ("1:N", DASHED, [left_edge("meas", 0), (14, row_y("meas", 0)), (14, 1002),
                     (402, 1002), (402, row_y("work", 6)), left_edge("work", 6)]),
    ("1:N", DASHED, [left_edge("meas", 1), (22, row_y("meas", 1)), (22, 1058),
                     (845, 1058), (845, row_y("mat", 4)), left_edge("mat", 4)]),
    ("1:N", DASHED, [left_edge("meas", 1), (8, row_y("meas", 1)), (8, 1046),
                     (813, 1046), (813, row_y("ops", 4)), left_edge("ops", 4)]),
]

LEGEND = (1220, 110, 380, 62)
TITLE_MAIN = "Схема данных учёта заказов (третья нормальная форма)"
TITLE_SUB = ("КИМ 09.02.07-5-2027, вариант БУ, задание 1 · PK — первичный ключ · "
             "FK — внешний ключ · 1:N — связь «один ко многим»")


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_svg():
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W}" height="{CANVAS_TOP}" '
        f'viewBox="0 0 {CANVAS_W} {CANVAS_TOP}">',
        f'<defs><linearGradient id="topStrip" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="#2563eb"/><stop offset="1" stop-color="#7c3aed"/>'
        f'</linearGradient></defs>',
        f'<rect width="{CANVAS_W}" height="{CANVAS_TOP}" fill="#ffffff"/>',
        # Верхняя градиентная полоса и подчёркивание заголовка — фирменный акцент.
        f'<rect x="0" y="0" width="{CANVAS_W}" height="10" fill="url(#topStrip)"/>',
        f'<text x="30" y="34" font-family="Segoe UI, Arial" font-size="24" '
        f'font-weight="700" fill="#0f172a">{esc(TITLE_MAIN)}</text>',
        f'<rect x="30" y="42" width="120" height="4" rx="2" fill="#2563eb"/>',
        f'<text x="30" y="62" font-family="Segoe UI, Arial" font-size="12" '
        f'fill="#475569">{esc(TITLE_SUB)}</text>',
    ]
    # Линии связей рисуем первыми: блоки перекроют их концы у рамок.
    for label, (color, dash), pts in ROUTES:
        d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.8"{da}/>')
    # Блоки сущностей.
    for e in ENTITIES:
        y0 = e.y + TITLE_SHIFT
        h = height_of(e)
        parts.append("<g>")
        parts.append(f'<rect x="{e.x}" y="{y0}" width="{e.w}" height="{h}" rx="6" '
                     f'fill="#ffffff" stroke="#334155" stroke-width="1.6"/>')
        parts.append(f'<path d="M {e.x} {y0} h {e.w} a 6 6 0 0 1 6 6 v {HEAD_H - 6} '
                     f'h {-e.w} z" fill="#1e3a8a"/>')
        parts.append(f'<text x="{e.x + 8}" y="{y0 + 24}" font-family="Segoe UI, Arial" '
                     f'font-size="12.5" font-weight="700" fill="#ffffff">{esc(e.title)}</text>')
        for i, (name, ftype, mark) in enumerate(e.fields):
            fy = y0 + HEAD_H + i * ROW_H
            if i % 2 == 1:
                parts.append(f'<rect x="{e.x + 1}" y="{fy}" width="{e.w - 2}" '
                             f'height="{ROW_H}" fill="#f1f5f9"/>')
            col = PK_RED if mark == "PK" else (FK_GREEN if mark == "FK" else "#0f172a")
            bold = "700" if mark else "400"
            parts.append(f'<text x="{e.x + 8}" y="{fy + 17}" font-family="Consolas, monospace" '
                         f'font-size="11.5" font-weight="{bold}" fill="{col}">{esc(name)}</text>')
            parts.append(f'<text x="{e.x + 162}" y="{fy + 17}" font-family="Consolas, monospace" '
                         f'font-size="10.5" fill="#475569">{esc(ftype)}</text>')
            if mark:
                parts.append(f'<text x="{e.x + e.w - 8}" y="{fy + 17}" font-family="Segoe UI, Arial" '
                             f'font-size="9.5" font-weight="700" fill="{col}" '
                             f'text-anchor="end">{mark}</text>')
        parts.append("</g>")
    # Точки на концах связей и подписи поверх блоков.
    for label, (color, _dash), pts in ROUTES:
        for x, y in (pts[0], pts[-1]):
            parts.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{color}"/>')
        if pts[0][0] <= 30:
            continue  # подписи левых пунктирных связей закрывали бы поля meas_units
        (x1, y1), (x2, y2) = pts[0], pts[1]
        mx, my = (x1 + x2) // 2, (y1 + y2) // 2
        parts.append(f'<rect x="{mx - 3}" y="{my - 12}" width="{8 * len(label) + 6}" '
                     f'height="15" rx="3" fill="#ffffff" opacity="0.92"/>')
        parts.append(f'<text x="{mx}" y="{my}" font-family="Segoe UI, Arial" '
                     f'font-size="10" fill="{color}">{esc(label)}</text>')
    lx, ly, lw, lh = LEGEND
    parts.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="5" '
                 f'fill="#f8fafc" stroke="#cbd5e1"/>')
    parts.append(f'<text x="{lx + 10}" y="{ly + 18}" font-family="Segoe UI, Arial" '
                 f'font-size="11" font-weight="700" fill="#0f172a">Обозначения</text>')
    parts.append(f'<text x="{lx + 10}" y="{ly + 34}" font-family="Segoe UI, Arial" '
                 f'font-size="10.5" fill="{PK_RED}">PK — первичный ключ</text>')
    parts.append(f'<text x="{lx + 150}" y="{ly + 34}" font-family="Segoe UI, Arial" '
                 f'font-size="10.5" fill="{FK_GREEN}">FK — внешний ключ</text>')
    parts.append(f'<text x="{lx + 10}" y="{ly + 50}" font-family="Segoe UI, Arial" '
                 f'font-size="10" fill="#475569">Серые пунктирные линии — связи по единицам измерения.</text>')
    # Подвал справа внизу (там нет связей и блоков) — как подвал в docx.
    parts.append(f'<text x="{CANVAS_W - 30}" y="{CANVAS_TOP - 14}" font-family="Segoe UI, Arial" '
                 f'font-size="10.5" fill="#94a3b8" text-anchor="end">'
                 f'КИМ 09.02.07-5-2027 · вариант БУ · ПМ.02 (ИТС-31)</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    html = ('<!DOCTYPE html>\n<html lang="ru"><head><meta charset="utf-8">\n'
            "<title>ER-диаграмма — КИМ 09.02.07-5-2027</title>\n<style>\n"
            "@page { size: A3 landscape; margin: 10mm; }\n"
            "body { margin: 0; background: #ffffff; }\n"
            "svg { width: 100%; height: auto; }\n</style></head><body>\n"
            + build_svg() + "\n</body></html>")
    with open(HTML_OUT, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("СОЗДАНО:", HTML_OUT)


if __name__ == "__main__":
    main()
