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
HTML_RU_OUT = os.path.join(HERE, "ER-диаграмма-RU.html")

# --- геометрия холста и оформление (не меняются) ---
CANVAS_W, CANVAS_TOP = 1660, 1080
TITLE_SHIFT = 34          # небольшой отступ блоков сверху (названия на листе нет)
HEAD_H, ROW_H = 38, 25    # высоты шапки таблицы и строки поля
INK_BLUE, INK_GREY = "#2563eb", "#94a3b8"
PK_RED, FK_GREEN = "#b91c1c", "#047857"

Entity = namedtuple("Entity", "key title x y w fields")

ENTITIES = [
    Entity("meas", "meas_units — единицы измерения", 30, 44, 356, [
        ("unit_id", "INTEGER", "PK"), ("unit_name", "TEXT", "")]),
    Entity("nom", "nomenclature — номенклатура", 30, 292, 384, [
        ("item_id", "INTEGER", "PK"), ("item_code", "TEXT", ""),
        ("item_name", "TEXT", ""), ("item_kind", "TEXT", ""),
        ("base_unit_id", "INTEGER", "FK"), ("prod_code", "TEXT", "")]),
    Entity("price", "item_prices — цены номенклатуры", 30, 540, 370, [
        ("price_id", "INTEGER", "PK"), ("priced_item_id", "INTEGER", "FK"),
        ("unit_price", "REAL", ""), ("currency_code", "TEXT", ""),
        ("effective_from", "TEXT", "")]),
    Entity("partner", "business_partners — контрагенты", 30, 740, 384, [
        ("partner_id", "INTEGER", "PK"), ("source_ref", "TEXT", ""),
        ("partner_name", "TEXT", ""), ("tax_no", "TEXT", ""),
        ("address_text", "TEXT", ""), ("phone_text", "TEXT", ""),
        ("partner_type", "TEXT", "")]),
    Entity("comp", "product_composition — состав изделия", 648, 44, 408, [
        ("line_id", "INTEGER", "PK"), ("finished_item_id", "INTEGER", "FK"),
        ("line_kind", "TEXT", ""), ("component_item_id", "INTEGER", "FK"),
        ("norm_qty", "REAL", ""), ("norm_unit_id", "INTEGER", "FK"),
        ("time_norm", "REAL", "")]),
    Entity("buyer", "buyer_orders — заказы покупателей", 648, 292, 392, [
        ("order_id", "INTEGER", "PK"), ("order_no", "TEXT", ""),
        ("placed_on", "TEXT", ""), ("executor_partner_id", "INTEGER", "FK"),
        ("buyer_partner_id", "INTEGER", "FK"), ("doc_total", "REAL", "")]),
    Entity("work", "work_orders — заказы на производство", 648, 540, 404, [
        ("work_order_id", "INTEGER", "PK"), ("work_no", "TEXT", ""),
        ("start_date", "TEXT", ""), ("shop_name", "TEXT", ""),
        ("manufactured_item_id", "INTEGER", "FK"), ("planned_qty", "REAL", ""),
        ("planned_unit_id", "INTEGER", "FK")]),
    Entity("mat", "work_order_materials — материалы работ", 1236, 44, 372, [
        ("need_id", "INTEGER", "PK"), ("work_order_ref", "INTEGER", "FK"),
        ("material_item_id", "INTEGER", "FK"), ("needed_qty", "REAL", ""),
        ("need_unit_id", "INTEGER", "FK")]),
    Entity("ops", "work_order_operations — операции работ", 1236, 292, 372, [
        ("op_line_id", "INTEGER", "PK"), ("work_order_ref", "INTEGER", "FK"),
        ("operation_item_id", "INTEGER", "FK"), ("op_qty", "REAL", ""),
        ("op_unit_id", "INTEGER", "FK")]),
    Entity("lines", "buyer_order_lines — строки заказа", 1236, 540, 388, [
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
    ("1:N", BLUE, [right_edge("meas", 0), (448, row_y("meas", 0)),
                   (448, row_y("nom", 4)), right_edge("nom", 4)]),
    ("1:N", BLUE, [right_edge("meas", 1), (466, row_y("meas", 1)),
                   (466, row_y("comp", 5)), left_edge("comp", 5)]),
    ("1:N", BLUE, [right_edge("nom", 2), (484, row_y("nom", 2)),
                   (484, row_y("price", 1)), right_edge("price", 1)]),
    ("1:N", BLUE, [right_edge("nom", 0), (502, row_y("nom", 0)),
                   (502, row_y("comp", 1)), left_edge("comp", 1)]),
    ("1:N (component)", BLUE, [right_edge("nom", 1), (520, row_y("nom", 1)),
                               (520, row_y("comp", 3)), left_edge("comp", 3)]),
    ("1:N", BLUE, [right_edge("partner", 0), (538, row_y("partner", 0)),
                   (538, row_y("buyer", 3)), left_edge("buyer", 3)]),
    ("1:N", BLUE, [right_edge("partner", 1), (556, row_y("partner", 1)),
                   (556, row_y("buyer", 4)), left_edge("buyer", 4)]),
    ("1:N", BLUE, [right_edge("buyer", 0), (1078, row_y("buyer", 0)),
                   (1078, row_y("lines", 1)), left_edge("lines", 1)]),
    ("1:N", BLUE, [right_edge("nom", 4), (574, row_y("nom", 4)), (574, 1012),
                   (1132, 1012), (1132, row_y("lines", 2)), left_edge("lines", 2)]),
    ("1:N", BLUE, [right_edge("nom", 3), (592, row_y("nom", 3)),
                   (592, row_y("work", 4)), left_edge("work", 4)]),
    ("1:N", BLUE, [right_edge("nom", 5), (610, row_y("nom", 5)), (610, 62),
                   (1150, 62), (1150, row_y("mat", 2)), left_edge("mat", 2)]),
    ("1:N", BLUE, [right_edge("nom", 3), (628, row_y("nom", 3)), (628, 1040),
                   (1168, 1040), (1168, row_y("ops", 2)), left_edge("ops", 2)]),
    ("1:N", BLUE, [right_edge("work", 0), (1096, row_y("work", 0)),
                   (1096, row_y("mat", 1)), left_edge("mat", 1)]),
    ("1:N", BLUE, [right_edge("work", 1), (1114, row_y("work", 1)),
                   (1114, row_y("ops", 1)), left_edge("ops", 1)]),
    # Связи по единицам измерения показаны серым пунктиром (как в легенде).
    ("1:N", DASHED, [left_edge("meas", 0), (14, row_y("meas", 0)), (14, 1028),
                     (610, 1028), (610, row_y("work", 6)), left_edge("work", 6)]),
    ("1:N", DASHED, [left_edge("meas", 1), (22, row_y("meas", 1)), (22, 1064),
                     (1186, 1064), (1186, row_y("mat", 4)), left_edge("mat", 4)]),
    ("1:N", DASHED, [left_edge("meas", 1), (8, row_y("meas", 1)), (8, 1052),
                     (1204, 1052), (1204, row_y("ops", 4)), left_edge("ops", 4)]),
]
# На самой диаграмме нет названия сверху, поясняющих надписей про ключи,
# легенды и реквизитов внизу (пояснения живут в README задания).

# --- Русская версия: те же таблицы и расстановка, названия полей на русском ---
RU_ENTITIES = [
    Entity("meas", "Единицы_измерения", 30, 44, 356, [
        ("ID_единицы_измерения", "INT", "PK"),
        ("Наименование", "STR", "")]),
    Entity("nom", "Номенклатура", 30, 292, 384, [
        ("ID_позиции", "INT", "PK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Артикул", "STR", ""),
        ("Наименование", "STR", ""),
        ("Код_производства", "STR", ""),
        ("Вид_позиции", "STR", "")]),
    Entity("price", "Расценки", 30, 540, 370, [
        ("ID_расценки", "INT", "PK"),
        ("ID_позиции", "INT", "FK"),
        ("Дата_действия", "STR", ""),
        ("Валюта", "STR", ""),
        ("Цена_за_единицу", "NUM", "")]),
    Entity("partner", "Контрагенты", 30, 740, 384, [
        ("ID_контрагента", "INT", "PK"),
        ("ИНН", "STR", ""),
        ("Наименование", "STR", ""),
        ("Роль_контрагента", "STR", ""),
        ("Адрес", "STR", ""),
        ("Телефон", "STR", ""),
        ("Код_источника", "STR", "")]),
    Entity("comp", "Состав_изделия", 648, 44, 408, [
        ("ID_строки_спецификации", "INT", "PK"),
        ("ID_изделия", "INT", "FK"),
        ("ID_компонента", "INT", "FK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Норма_времени", "NUM", ""),
        ("Количество", "NUM", ""),
        ("Вид_строки", "STR", "")]),
    Entity("buyer", "Заказ_покупателя", 648, 292, 392, [
        ("ID_заказа_покупателя", "INT", "PK"),
        ("ID_исполнителя", "INT", "FK"),
        ("ID_покупателя", "INT", "FK"),
        ("Номер_документа", "STR", ""),
        ("Сумма_документа", "NUM", ""),
        ("Дата_документа", "STR", "")]),
    Entity("work", "Заказ_на_производство", 648, 540, 404, [
        ("ID_заказа_на_производство", "INT", "PK"),
        ("ID_изделия", "INT", "FK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Дата_начала", "STR", ""),
        ("Номер_документа", "STR", ""),
        ("Количество", "NUM", ""),
        ("Подразделение", "STR", "")]),
    Entity("mat", "Расход_материалов", 1236, 44, 372, [
        ("ID_строки_расхода", "INT", "PK"),
        ("ID_заказа_на_производство", "INT", "FK"),
        ("ID_позиции", "INT", "FK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Количество", "NUM", "")]),
    Entity("ops", "Технологические_операции", 1236, 292, 372, [
        ("ID_строки_операции", "INT", "PK"),
        ("ID_заказа_на_производство", "INT", "FK"),
        ("ID_операции", "INT", "FK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Количество", "NUM", "")]),
    Entity("lines", "Строка_заказа_покупателя", 1236, 540, 388, [
        ("ID_строки_заказа", "INT", "PK"),
        ("ID_заказа_покупателя", "INT", "FK"),
        ("ID_позиции", "INT", "FK"),
        ("Сумма_скидки", "NUM", ""),
        ("Цена_за_единицу", "NUM", ""),
        ("Сумма_строки", "NUM", ""),
        ("Количество", "NUM", "")]),
]

# Связи русской версии по тем же каналам, что у draw.io-варианта.
# Пунктиром — ссылки на справочник единиц измерения.
RU_ROUTES = [
    ("1:М", DASHED, [right_edge("meas", 0), (448, row_y("meas", 0)),
                     (448, row_y("nom", 1)), right_edge("nom", 1)]),
    ("1:М", DASHED, [right_edge("meas", 1), (466, row_y("meas", 1)),
                     (466, row_y("comp", 3)), left_edge("comp", 3)]),
    ("1:М", BLUE, [right_edge("nom", 3), (484, row_y("nom", 3)),
                   (484, row_y("price", 1)), right_edge("price", 1)]),
    ("1:М (изделие)", BLUE, [right_edge("nom", 0), (502, row_y("nom", 0)),
                             (502, row_y("comp", 1)), left_edge("comp", 1)]),
    ("1:М (компонент)", BLUE, [right_edge("nom", 0), (520, row_y("nom", 0)),
                               (520, row_y("comp", 2)), left_edge("comp", 2)]),
    ("1:М", BLUE, [right_edge("partner", 0), (538, row_y("partner", 0)),
                   (538, row_y("buyer", 1)), left_edge("buyer", 1)]),
    ("1:М", BLUE, [right_edge("partner", 0), (556, row_y("partner", 0)),
                   (556, row_y("buyer", 2)), left_edge("buyer", 2)]),
    ("1:М", BLUE, [right_edge("buyer", 0), (1078, row_y("buyer", 0)),
                   (1078, row_y("lines", 1)), left_edge("lines", 1)]),
    ("1:М", BLUE, [right_edge("nom", 0), (574, row_y("nom", 0)), (574, 1012),
                   (1132, 1012), (1132, row_y("lines", 2)), left_edge("lines", 2)]),
    ("1:М", BLUE, [right_edge("nom", 0), (592, row_y("nom", 0)),
                   (592, row_y("work", 1)), left_edge("work", 1)]),
    ("1:М", BLUE, [right_edge("nom", 0), (610, row_y("nom", 0)), (610, 62),
                   (1150, 62), (1150, row_y("mat", 2)), left_edge("mat", 2)]),
    ("1:М", BLUE, [right_edge("nom", 0), (628, row_y("nom", 0)), (628, 1040),
                   (1168, 1040), (1168, row_y("ops", 2)), left_edge("ops", 2)]),
    ("1:М", BLUE, [right_edge("work", 0), (1096, row_y("work", 0)),
                   (1096, row_y("mat", 1)), left_edge("mat", 1)]),
    ("1:М", BLUE, [right_edge("work", 0), (1114, row_y("work", 0)),
                   (1114, row_y("ops", 1)), left_edge("ops", 1)]),
    ("1:М", DASHED, [left_edge("meas", 0), (14, row_y("meas", 0)), (14, 1028),
                     (610, 1028), (610, row_y("work", 2)), left_edge("work", 2)]),
    ("1:М", DASHED, [left_edge("meas", 1), (22, row_y("meas", 1)), (22, 1064),
                     (1186, 1064), (1186, row_y("mat", 3)), left_edge("mat", 3)]),
    ("1:М", DASHED, [left_edge("meas", 1), (8, row_y("meas", 1)), (8, 1052),
                     (1204, 1052), (1204, row_y("ops", 3)), left_edge("ops", 3)]),
]


def type_dx(ent):
    """Сдвиг колонки типов: 162 для английских имен, шире для длинных русских."""
    longest = max((len(name) for name, _t, _m in ent.fields), default=0)
    return min(max(162, int(longest * 6.9) + 14), ent.w - 92)


def label_positions(routes):
    """Позиции подписей связей; совпадающие подписи (линии из одной точки)
    сдвигаются вверх, чтобы не налезать друг на друга. None — без подписи."""
    placed, out = [], []
    for _label, _style, pts in routes:
        if pts[0][0] <= 30:
            out.append(None)
            continue
        (x1, y1), (x2, y2) = pts[0], pts[1]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        for _ in range(6):
            if any(abs(mx - px) < 86 and abs(my - py) < 16 for px, py in placed):
                my -= 18
            else:
                break
        placed.append((mx, my))
        out.append((mx, my))
    return out


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_svg(entities=None, routes=None):
    entities = ENTITIES if entities is None else entities
    routes = ROUTES if routes is None else routes
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W}" height="{CANVAS_TOP}" '
        f'viewBox="0 0 {CANVAS_W} {CANVAS_TOP}">',
        f'<defs>'
        f'<linearGradient id="topStrip" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="#2563eb"/><stop offset="1" stop-color="#7c3aed"/>'
        f'</linearGradient>'
        f'<linearGradient id="entityGrad" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="#1e3a8a"/><stop offset="0.55" stop-color="#2563eb"/>'
        f'<stop offset="1" stop-color="#7c3aed"/></linearGradient>'
        f'<pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1.3" fill="#dbe4f0"/></pattern>'
        f'<filter id="boxShadow" x="-20%" y="-20%" width="140%" height="140%">'
        f'<feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#0f172a" flood-opacity="0.16"/>'
        f'</filter></defs>',
        f'<rect width="{CANVAS_W}" height="{CANVAS_TOP}" fill="#f8fafc"/>',
        f'<rect width="{CANVAS_W}" height="{CANVAS_TOP}" fill="url(#dots)"/>',
        # Верхняя градиентная полоса — фирменный акцент (без названия сверху).
        f'<rect x="0" y="0" width="{CANVAS_W}" height="10" fill="url(#topStrip)"/>',
    ]
    # Линии связей рисуем первыми: блоки перекроют их концы у рамок.
    for label, (color, dash), pts in routes:
        d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.8"{da}/>')
    # Блоки сущностей.
    for e in entities:
        y0 = e.y + TITLE_SHIFT
        h = height_of(e)
        parts.append("<g>")
        parts.append(f'<rect x="{e.x}" y="{y0}" width="{e.w}" height="{h}" rx="9" '
                     f'fill="#ffffff" stroke="#cbd5e1" stroke-width="1.4" filter="url(#boxShadow)"/>')
        parts.append(f'<path d="M {e.x} {y0} h {e.w} a 9 9 0 0 1 9 9 v {HEAD_H - 9} '
                     f'h {-e.w} z" fill="url(#entityGrad)"/>')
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
            parts.append(f'<text x="{e.x + type_dx(e)}" y="{fy + 17}" font-family="Consolas, monospace" '
                         f'font-size="10.5" fill="#475569">{esc(ftype)}</text>')
            if mark:
                pill = "#fee2e2" if mark == "PK" else "#d1fae5"
                parts.append(f'<rect x="{e.x + e.w - 34}" y="{fy + 4}" width="26" height="17" '
                             f'rx="8.5" fill="{pill}"/>')
                parts.append(f'<text x="{e.x + e.w - 21}" y="{fy + 17}" font-family="Segoe UI, Arial" '
                             f'font-size="9.5" font-weight="700" fill="{col}" '
                             f'text-anchor="middle">{mark}</text>')
        parts.append("</g>")
    # Точки на концах связей и подписи поверх блоков.
    for (label, (color, _dash), pts), pos in zip(routes, label_positions(routes)):
        for x, y in (pts[0], pts[-1]):
            parts.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{color}"/>')
        if pos is None:
            continue  # подписи левых пунктирных связей закрывали бы поля справочника
        mx, my = pos
        parts.append(f'<rect x="{mx - 3:g}" y="{my - 12:g}" width="{8 * len(label) + 6}" '
                     f'height="15" rx="3" fill="#ffffff" opacity="0.92"/>')
        parts.append(f'<text x="{mx:g}" y="{my:g}" font-family="Segoe UI, Arial" '
                     f'font-size="10" fill="{color}">{esc(label)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def write_html(path, title, entities, routes):
    html = ('<!DOCTYPE html>\n<html lang="ru"><head><meta charset="utf-8">\n'
            f"<title>{title}</title>\n<style>\n"
            "@page { size: A3 landscape; margin: 10mm; }\n"
            "body { margin: 0; background: #ffffff; }\n"
            "svg { width: 100%; height: auto; }\n</style></head><body>\n"
            + build_svg(entities, routes) + "\n</body></html>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("СОЗДАНО:", path)


def main():
    write_html(HTML_OUT, "ER-диаграмма — КИМ 09.02.07-5-2027", ENTITIES, ROUTES)
    write_html(HTML_RU_OUT, "ER-диаграмма (русская версия) — КИМ 09.02.07-5-2027",
               RU_ENTITIES, RU_ROUTES)


if __name__ == "__main__":
    main()
