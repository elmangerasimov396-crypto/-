# -*- coding: utf-8 -*-
"""Генерация ER-диаграммы (3НФ) в HTML/SVG для печати в PDF."""

import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "ER-диаграмма.html")

W, H = 1660, 1080
DY = 70

entities = {
    "units": dict(
        title="units — единицы измерения",
        x=30,
        y=30,
        w=300,
        fields=[("id", "INTEGER", "PK"), ("name", "TEXT", "")],
    ),
    "items": dict(
        title="items — номенклатура",
        x=30,
        y=180,
        w=330,
        fields=[
            ("id", "INTEGER", "PK"),
            ("code", "TEXT", ""),
            ("name", "TEXT", ""),
            ("item_type", "TEXT", ""),
            ("unit_id", "INTEGER", "FK"),
            ("production_code", "TEXT", ""),
        ],
    ),
    "prices": dict(
        title="prices — цены",
        x=30,
        y=500,
        w=300,
        fields=[
            ("id", "INTEGER", "PK"),
            ("item_id", "INTEGER", "FK"),
            ("price", "REAL", ""),
            ("currency", "TEXT", ""),
            ("valid_from", "TEXT", ""),
        ],
    ),
    "spec": dict(
        title="product_specifications — спецификация",
        x=410,
        y=30,
        w=370,
        fields=[
            ("id", "INTEGER", "PK"),
            ("product_id", "INTEGER", "FK"),
            ("line_type", "TEXT", ""),
            ("component_id", "INTEGER", "FK"),
            ("quantity", "REAL", ""),
            ("unit_id", "INTEGER", "FK"),
            ("norm_time", "REAL", ""),
        ],
    ),
    "counterparties": dict(
        title="counterparties — контрагенты",
        x=410,
        y=360,
        w=350,
        fields=[
            ("id", "INTEGER", "PK"),
            ("external_id", "TEXT", ""),
            ("name", "TEXT", ""),
            ("inn", "TEXT", ""),
            ("address", "TEXT", ""),
            ("phone", "TEXT", ""),
            ("type", "TEXT", ""),
        ],
    ),
    "customer_orders": dict(
        title="customer_orders — заказы покупателей",
        x=410,
        y=690,
        w=350,
        fields=[
            ("id", "INTEGER", "PK"),
            ("number", "TEXT", ""),
            ("order_date", "TEXT", ""),
            ("executor_id", "INTEGER", "FK"),
            ("customer_id", "INTEGER", "FK"),
            ("total_amount", "REAL", ""),
        ],
    ),
    "production_orders": dict(
        title="production_orders — заказы на производство",
        x=830,
        y=30,
        w=360,
        fields=[
            ("id", "INTEGER", "PK"),
            ("number", "TEXT", ""),
            ("launch_date", "TEXT", ""),
            ("division", "TEXT", ""),
            ("product_id", "INTEGER", "FK"),
            ("quantity", "REAL", ""),
            ("unit_id", "INTEGER", "FK"),
        ],
    ),
    "production_order_materials": dict(
        title="production_order_materials — потребность в материалах",
        x=830,
        y=340,
        w=360,
        fields=[
            ("id", "INTEGER", "PK"),
            ("production_order_id", "INTEGER", "FK"),
            ("item_id", "INTEGER", "FK"),
            ("quantity", "REAL", ""),
            ("unit_id", "INTEGER", "FK"),
        ],
    ),
    "production_order_operations": dict(
        title="production_order_operations — операции",
        x=830,
        y=600,
        w=360,
        fields=[
            ("id", "INTEGER", "PK"),
            ("production_order_id", "INTEGER", "FK"),
            ("operation_id", "INTEGER", "FK"),
            ("quantity", "REAL", ""),
            ("unit_id", "INTEGER", "FK"),
        ],
    ),
    "customer_order_items": dict(
        title="customer_order_items — позиции заказа",
        x=1260,
        y=690,
        w=350,
        fields=[
            ("id", "INTEGER", "PK"),
            ("order_id", "INTEGER", "FK"),
            ("item_id", "INTEGER", "FK"),
            ("quantity", "REAL", ""),
            ("price", "REAL", ""),
            ("discount", "REAL", ""),
            ("amount", "REAL", ""),
        ],
    ),
}

HEADER_H = 38
ROW_H = 25
PAD = 8


def box_h(e):
    return HEADER_H + len(e["fields"]) * ROW_H + PAD


# (from_box, to_box, points, label, color, dash)
rels = [
    ("units", "items", [(180, 30 + box_h(entities["units"])), (180, 180)], "1:N", "#0F766E", ""),
    ("units", "spec", [(330, 75), (410, 75)], "1:N", "#0F766E", ""),
    ("items", "prices", [(195, 180 + box_h(entities["items"])), (195, 500)], "1:N", "#0F766E", ""),
    ("items", "spec", [(360, 210), (410, 210)], "1:N (product_id)", "#0F766E", ""),
    ("items", "spec", [(360, 245), (410, 245)], "1:N (component_id)", "#0F766E", ""),
    (
        "counterparties",
        "customer_orders",
        [(585, 360 + box_h(entities["counterparties"])), (585, 690)],
        "1:N",
        "#0F766E",
        "",
    ),
    ("customer_orders", "customer_order_items", [(760, 800), (1260, 800)], "1:N", "#0F766E", ""),
    (
        "items",
        "customer_order_items",
        [
            (290, 180 + box_h(entities["items"])),
            (290, 955),
            (1435, 955),
            (1435, 690 + box_h(entities["customer_order_items"])),
        ],
        "1:N",
        "#0F766E",
        "",
    ),
    (
        "items",
        "production_orders",
        [(250, 180), (250, 12), (1010, 12), (1010, 30)],
        "1:N",
        "#0F766E",
        "",
    ),
    (
        "items",
        "production_order_materials",
        [(360, 315), (790, 315), (790, 405), (830, 405)],
        "1:N",
        "#0F766E",
        "",
    ),
    (
        "items",
        "production_order_operations",
        [(360, 335), (805, 335), (805, 665), (830, 665)],
        "1:N",
        "#0F766E",
        "",
    ),
    (
        "production_orders",
        "production_order_materials",
        [(1010, 30 + box_h(entities["production_orders"])), (1010, 340)],
        "1:N",
        "#0F766E",
        "",
    ),
    (
        "production_orders",
        "production_order_operations",
        [(1190, 160), (1225, 160), (1225, 665), (1190, 665)],
        "1:N",
        "#0F766E",
        "",
    ),
    # Связи по единицам измерения (тонкие, пунктир)
    (
        "units",
        "production_orders",
        [(90, 30), (90, 4), (1010, 4), (1010, 30)],
        "1:N",
        "#9CA3AF",
        "5,4",
    ),
    (
        "units",
        "production_order_materials",
        [(30, 100), (14, 100), (14, 945), (790, 945), (790, 430), (830, 430)],
        "1:N",
        "#9CA3AF",
        "5,4",
    ),
    (
        "units",
        "production_order_operations",
        [(30, 115), (22, 115), (22, 965), (800, 965), (800, 700), (830, 700)],
        "1:N",
        "#9CA3AF",
        "5,4",
    ),
]


rels = [
    (a, b, [(x, y + DY) for x, y in pts], label, color, dash)
    for a, b, pts, label, color, dash in rels
]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


svg = []
svg.append(
    '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
    % (W, H, W, H)
)
svg.append('<rect width="%d" height="%d" fill="#FFFBEB"/>' % (W, H))
svg.append(
    '<text x="30" y="26" font-family="Calibri, Arial" font-size="26" font-weight="700" fill="#111827">ER-диаграмма ИС учёта заказов (3НФ)</text>'
)
svg.append(
    '<text x="30" y="48" font-family="Calibri, Arial" font-size="12" fill="#6B7280">КИМ 09.02.07-5-2027, вариант БУ, задание 1 · PK — первичный ключ, FK — внешний ключ, 1:N — связь «один ко многим»</text>'
)

# Коннекторы (под боксами)
for a, b, pts, label, color, dash in rels:
    d = "M " + " L ".join("%d %d" % (x, y) for x, y in pts)
    da = (' stroke-dasharray="%s"' % dash) if dash else ""
    svg.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.2"%s/>' % (d, color, da))
    # маленькие кружки на концах
    for x, y in (pts[0], pts[-1]):
        svg.append('<circle cx="%d" cy="%d" r="4.0" fill="%s"/>' % (x, y, color))
    # подпись у середины первого сегмента
    x1, y1 = pts[0]
    x2, y2 = pts[1]
    mx, my = (x1 + x2) // 2, (y1 + y2) // 2
    svg.append(
        '<rect x="%d" y="%d" width="%d" height="15" rx="3" fill="#FFFFFF" opacity="0.95"/>'
        % (mx - 3, my - 12, 8 * len(label) + 6)
    )
    svg.append(
        '<text x="%d" y="%d" font-family="Calibri, Arial" font-size="10" fill="%s">%s</text>'
        % (mx, my, color, esc(label))
    )

# Боксы
for key, e in entities.items():
    x, y, w = e["x"], e["y"] + DY, e["w"]
    h = box_h(e)
    svg.append("<g>")
    svg.append(
        '<rect x="%d" y="%d" width="%d" height="%d" rx="10" fill="#FFFFFF" stroke="#374151" stroke-width="1.8"/>'
        % (x, y, w, h)
    )
    svg.append(
        '<path d="M %d %d h %d a 6 6 0 0 1 6 6 v %d h -%d z" fill="#065F46"/>'
        % (x, y, w, HEADER_H - 6, w)
    )
    svg.append(
        '<text x="%d" y="%d" font-family="Calibri, Arial" font-size="12.5" font-weight="700" fill="#FFFFFF">%s</text>'
        % (x + 8, y + 24, esc(e["title"]))
    )
    for i, (name, typ, k) in enumerate(e["fields"]):
        fy = y + HEADER_H + i * ROW_H
        if i % 2 == 1:
            svg.append(
                '<rect x="%d" y="%d" width="%d" height="%d" fill="#F0FDF4"/>'
                % (x + 1, fy, w - 2, ROW_H)
            )
        color = "#9D174D" if k == "PK" else ("#0369A1" if k == "FK" else "#111827")
        weight = "700" if k in ("PK", "FK") else "400"
        svg.append(
            '<text x="%d" y="%d" font-family="Courier New, monospace" font-size="11.5" font-weight="%s" fill="%s">%s</text>'
            % (x + 8, fy + 17, weight, color, esc(name))
        )
        svg.append(
            '<text x="%d" y="%d" font-family="Courier New, monospace" font-size="10.5" fill="#6B7280">%s</text>'
            % (x + 150, fy + 17, esc(typ))
        )
        if k:
            svg.append(
                '<text x="%d" y="%d" font-family="Calibri, Arial" font-size="9.5" font-weight="700" fill="%s" text-anchor="end">%s</text>'
                % (x + w - 8, fy + 17, color, k)
            )
    svg.append("</g>")

# Легенда
lx, ly = 1260, 35
svg.append(
    '<rect x="%d" y="%d" width="300" height="62" rx="5" fill="#ECFDF5" stroke="#A7F3D0"/>'
    % (lx, ly)
)
svg.append(
    '<text x="%d" y="%d" font-family="Calibri, Arial" font-size="11" font-weight="700" fill="#111827">Обозначения</text>'
    % (lx + 10, ly + 18)
)
svg.append(
    '<text x="%d" y="%d" font-family="Calibri, Arial" font-size="10.5" fill="#9D174D">PK — первичный ключ</text>'
    % (lx + 10, ly + 34)
)
svg.append(
    '<text x="%d" y="%d" font-family="Calibri, Arial" font-size="10.5" fill="#0369A1">FK — внешний ключ</text>'
    % (lx + 150, ly + 34)
)
svg.append(
    '<text x="%d" y="%d" font-family="Calibri, Arial" font-size="10" fill="#6B7280">Серые пунктирные линии — связи по единицам измерения.</text>'
    % (lx + 10, ly + 50)
)
svg.append("</svg>")

html = (
    """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<title>ER-диаграмма — КИМ 09.02.07-5-2027</title>
<style>
@page { size: A3 landscape; margin: 8mm; }
body { margin: 0; background: #FFFBEB; }
svg { width: 100%; height: auto; }
</style></head><body>
"""
    + "\n".join(svg)
    + """
</body></html>"""
)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("СОЗДАНО:", OUT)
