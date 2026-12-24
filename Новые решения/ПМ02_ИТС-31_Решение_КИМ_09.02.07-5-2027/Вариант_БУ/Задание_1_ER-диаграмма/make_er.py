# -*- coding: utf-8 -*-
"""Генерация ER-диаграммы (3НФ) в HTML/SVG для печати в PDF."""

import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "ER-диаграмма.html")

W, H = 1660, 1080
DY = 70

# Раскладка v2: справочники и заказы слева, номенклатура/цены/спецификация
# в центре, производство справа, единицы измерения — сверху справа.
entities = {
    "counterparties": dict(
        title="counterparties — контрагенты",
        x=30,
        y=30,
        w=350,
        group="ref",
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
        x=30,
        y=320,
        w=350,
        group="orders",
        fields=[
            ("id", "INTEGER", "PK"),
            ("number", "TEXT", ""),
            ("order_date", "TEXT", ""),
            ("executor_id", "INTEGER", "FK"),
            ("customer_id", "INTEGER", "FK"),
            ("total_amount", "REAL", ""),
        ],
    ),
    "customer_order_items": dict(
        title="customer_order_items — позиции заказа",
        x=30,
        y=590,
        w=350,
        group="orders",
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
    "items": dict(
        title="items — номенклатура",
        x=460,
        y=30,
        w=330,
        group="ref",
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
        x=460,
        y=300,
        w=300,
        group="ref",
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
        x=460,
        y=540,
        w=370,
        group="spec",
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
    "production_orders": dict(
        title="production_orders — заказы на производство",
        x=910,
        y=30,
        w=360,
        group="prod",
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
        x=910,
        y=330,
        w=360,
        group="prod",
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
        x=910,
        y=570,
        w=360,
        group="prod",
        fields=[
            ("id", "INTEGER", "PK"),
            ("production_order_id", "INTEGER", "FK"),
            ("operation_id", "INTEGER", "FK"),
            ("quantity", "REAL", ""),
            ("unit_id", "INTEGER", "FK"),
        ],
    ),
    "units": dict(
        title="units — единицы измерения",
        x=1350,
        y=30,
        w=300,
        group="ref",
        fields=[("id", "INTEGER", "PK"), ("name", "TEXT", "")],
    ),
}

HEADER_H = 38
ROW_H = 25
PAD = 8

# Цвета шапок по группам (новый дизайн v4 — тёмная тема)
GROUP_COLORS = {
    "ref": "#2563EB",  # справочники — синий
    "orders": "#C026D3",  # заказы — фуксия
    "prod": "#16A34A",  # производство — зелёный
    "spec": "#D97706",  # спецификация — янтарный
}
LINE_SOLID = "#38BDF8"
LINE_DASH = "#64748B"
PK_COLOR = "#FB7185"
FK_COLOR = "#93C5FD"
FONT = "Cambria, Cochin, Georgia, serif"
FONT_SANS = "Verdana, Geneva, sans-serif"
MONO = "Lucida Console, monospace"


def box_h(e):
    return HEADER_H + len(e["fields"]) * ROW_H + PAD


# (from_box, to_box, points, label, color, dash) — координаты до сдвига DY
rels = [
    # Каналы над заголовком: единицы -> номенклатура и единицы -> производство
    ("units", "items", [(1500, 30), (1500, 16), (625, 16), (625, 30)], "1:N", LINE_SOLID, ""),
    (
        "units",
        "production_orders",
        [(1560, 30), (1560, 8), (1090, 8), (1090, 30)],
        "1:N",
        LINE_SOLID,
        "",
    ),
    # Номенклатура: вниз к ценам, влево к спецификации, вправо к производству
    ("items", "prices", [(610, 226), (610, 300)], "1:N", LINE_SOLID, ""),
    (
        "items",
        "spec",
        [(460, 175), (405, 175), (405, 590), (460, 590)],
        "1:N (product_id)",
        LINE_SOLID,
        "",
    ),
    (
        "items",
        "spec",
        [(460, 195), (420, 195), (420, 615), (460, 615)],
        "1:N (component_id)",
        LINE_SOLID,
        "",
    ),
    ("items", "production_orders", [(790, 130), (910, 130)], "1:N", LINE_SOLID, ""),
    (
        "items",
        "production_order_materials",
        [(790, 210), (884, 210), (884, 415), (910, 415)],
        "1:N",
        LINE_SOLID,
        "",
    ),
    (
        "items",
        "production_order_operations",
        [(790, 224), (898, 224), (898, 640), (910, 640)],
        "1:N",
        LINE_SOLID,
        "",
    ),
    # Заказы: контрагенты -> заказы -> позиции (левая колонка)
    ("counterparties", "customer_orders", [(205, 251), (205, 320)], "1:N", LINE_SOLID, ""),
    ("customer_orders", "customer_order_items", [(205, 516), (205, 590)], "1:N", LINE_SOLID, ""),
    # Номенклатура -> позиции заказа (обход снизу слева)
    (
        "items",
        "customer_order_items",
        [(460, 140), (395, 140), (395, 870), (14, 870), (14, 700), (30, 700)],
        "1:N",
        LINE_SOLID,
        "",
    ),
    # Производство: заказ -> материалы/операции
    (
        "production_orders",
        "production_order_materials",
        [(1090, 251), (1090, 330)],
        "1:N",
        LINE_SOLID,
        "",
    ),
    (
        "production_orders",
        "production_order_operations",
        [(1270, 160), (1280, 160), (1280, 640), (1270, 640)],
        "1:N",
        LINE_SOLID,
        "",
    ),
    # Связи по единицам измерения (тонкие, пунктир) — справа вниз
    (
        "units",
        "production_order_materials",
        [(1400, 126), (1400, 770), (1312, 770), (1312, 415), (1270, 415)],
        "1:N",
        LINE_DASH,
        "6,4",
    ),
    (
        "units",
        "production_order_operations",
        [(1370, 126), (1370, 800), (1296, 800), (1296, 670), (1270, 670)],
        "1:N",
        LINE_DASH,
        "6,4",
    ),
    (
        "units",
        "spec",
        [(1450, 126), (1450, 860), (842, 860), (842, 650), (830, 650)],
        "1:N",
        LINE_DASH,
        "6,4",
    ),
]

rels = [
    (a, b, [(x, y + DY) for x, y in pts], label, color, dash)
    for a, b, pts, label, color, dash in rels
]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def longest_segment(pts):
    """Индекс самого длинного сегмента и признак вертикали."""
    best, best_len, best_vertical = 0, -1, False
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        length = abs(x2 - x1) + abs(y2 - y1)
        if length > best_len:
            best, best_len, best_vertical = i, length, abs(y2 - y1) > abs(x2 - x1)
    return best, best_vertical


svg = []
svg.append(
    '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'
    % (W, H, W, H)
)
svg.append("<defs>")
svg.append('<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">')
svg.append('<path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1E293B" stroke-width="1"/>')
svg.append("</pattern>")
svg.append('<pattern id="grid2" width="200" height="200" patternUnits="userSpaceOnUse">')
svg.append('<path d="M 200 0 L 0 0 0 200" fill="none" stroke="#334155" stroke-width="1"/>')
svg.append("</pattern>")
svg.append(
    '<marker id="arrowS" markerWidth="10" markerHeight="8" refX="9" refY="4" '
    'orient="auto" markerUnits="userSpaceOnUse">'
    '<path d="M 0 0 L 10 4 L 0 8 Z" fill="#38BDF8"/></marker>'
)
svg.append(
    '<marker id="arrowD" markerWidth="10" markerHeight="8" refX="9" refY="4" '
    'orient="auto" markerUnits="userSpaceOnUse">'
    '<path d="M 0 0 L 10 4 L 0 8 Z" fill="#94A3B8"/></marker>'
)
svg.append("</defs>")
svg.append('<rect width="%d" height="%d" fill="#0F172A"/>' % (W, H))
svg.append('<rect width="%d" height="%d" fill="url(#grid)"/>' % (W, H))
svg.append('<rect width="%d" height="%d" fill="url(#grid2)"/>' % (W, H))
svg.append(
    '<text x="30" y="30" font-family="%s" font-size="24" font-weight="700" fill="#F8FAFC">'
    "ER-диаграмма ИС учёта заказов (3НФ)</text>" % FONT
)
svg.append(
    '<text x="30" y="52" font-family="%s" font-size="11.5" fill="#94A3B8">'
    "КИМ 09.02.07-5-2027, вариант БУ, задание 1 · PK — первичный ключ, FK — внешний ключ, "
    "1:N — связь «один ко многим»</text>" % FONT_SANS
)
svg.append('<line x1="30" y1="64" x2="1630" y2="64" stroke="#38BDF8" stroke-width="2"/>')

# Коннекторы (под боксами)
for a, b, pts, label, color, dash in rels:
    d = "M " + " L ".join("%d %d" % (x, y) for x, y in pts)
    da = (' stroke-dasharray="%s"' % dash) if dash else ""
    marker = ' marker-end="url(#arrowD)"' if dash else ' marker-end="url(#arrowS)"'
    svg.append(
        '<path d="%s" fill="none" stroke="%s" stroke-width="2"%s%s/>' % (d, color, da, marker)
    )
    x0, y0 = pts[0]
    svg.append('<circle cx="%d" cy="%d" r="3.5" fill="%s"/>' % (x0, y0, color))
    idx, vertical = longest_segment(pts)
    (x1, y1), (x2, y2) = pts[idx], pts[idx + 1]
    mx, my = (x1 + x2) // 2, (y1 + y2) // 2
    rect_w = 8 * len(label) + 8
    label_fg = "#94A3B8" if dash else color
    if vertical:
        # Подпись вдоль вертикального сегмента (повёрнута на 90°)
        svg.append(
            '<g transform="rotate(-90 %d %d)">'
            '<rect x="%d" y="%d" width="%d" height="16" rx="2" fill="#0F172A" '
            'stroke="#475569" stroke-width="1"/>'
            '<text x="%d" y="%d" font-family="%s" font-size="10" fill="%s" text-anchor="middle">%s</text>'
            "</g>"
            % (mx, my, mx - rect_w // 2, my - 8, rect_w, mx, my + 3.5, FONT, label_fg, esc(label))
        )
    else:
        svg.append(
            '<rect x="%d" y="%d" width="%d" height="16" rx="2" fill="#0F172A" '
            'stroke="#475569" stroke-width="1"/>' % (mx - rect_w // 2, my - 8, rect_w)
        )
        svg.append(
            '<text x="%d" y="%d" font-family="%s" font-size="10" fill="%s" text-anchor="middle">%s</text>'
            % (mx, my + 3.5, FONT, label_fg, esc(label))
        )

# Боксы
for key, e in entities.items():
    x, y, w = e["x"], e["y"] + DY, e["w"]
    h = box_h(e)
    header = GROUP_COLORS[e["group"]]
    svg.append("<g>")
    svg.append(
        '<rect x="%d" y="%d" width="%d" height="%d" fill="#1E293B" stroke="#475569" stroke-width="1.6"/>'
        % (x, y, w, h)
    )
    # Шапка (прямые углы, тёмная тема)
    svg.append(
        '<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (x, y, w, HEADER_H, header)
    )
    svg.append(
        '<text x="%d" y="%d" font-family="%s" font-size="11.5" font-weight="700" fill="#FFFFFF">%s</text>'
        % (x + 8, y + 24, FONT, esc(e["title"]))
    )
    for i, (name, typ, k) in enumerate(e["fields"]):
        fy = y + HEADER_H + i * ROW_H
        if i % 2 == 1:
            svg.append(
                '<rect x="%d" y="%d" width="%d" height="%d" fill="#273449"/>'
                % (x + 1, fy, w - 2, ROW_H)
            )
        color = PK_COLOR if k == "PK" else (FK_COLOR if k == "FK" else "#E2E8F0")
        weight = "700" if k in ("PK", "FK") else "400"
        svg.append(
            '<text x="%d" y="%d" font-family="%s" font-size="11.5" font-weight="%s" fill="%s">%s</text>'
            % (x + 8, fy + 17, MONO, weight, color, esc(name))
        )
        svg.append(
            '<text x="%d" y="%d" font-family="%s" font-size="10.5" fill="#94A3B8">%s</text>'
            % (x + 150, fy + 17, MONO, esc(typ))
        )
        if k:
            svg.append(
                '<text x="%d" y="%d" font-family="%s" font-size="9.5" font-weight="700" fill="%s" '
                'text-anchor="end">%s</text>' % (x + w - 8, fy + 17, FONT, color, k)
            )
    svg.append("</g>")

# Легенда (правый нижний угол)
lx, ly = 1330, 955
svg.append(
    '<rect x="%d" y="%d" width="320" height="62" rx="2" fill="#1E293B" stroke="#475569" stroke-width="1.5"/>'
    % (lx, ly)
)
svg.append(
    '<text x="%d" y="%d" font-family="%s" font-size="11" font-weight="700" fill="#F8FAFC">Обозначения</text>'
    % (lx + 10, ly + 18, FONT)
)
svg.append(
    '<text x="%d" y="%d" font-family="%s" font-size="10.5" fill="%s">PK — первичный ключ</text>'
    % (lx + 10, ly + 34, FONT, PK_COLOR)
)
svg.append(
    '<text x="%d" y="%d" font-family="%s" font-size="10.5" fill="%s">FK — внешний ключ</text>'
    % (lx + 155, ly + 34, FONT, FK_COLOR)
)
svg.append(
    '<text x="%d" y="%d" font-family="%s" font-size="10" fill="#94A3B8">'
    "Серые пунктирные линии — связи по единицам измерения.</text>" % (lx + 10, ly + 50, FONT)
)
svg.append("</svg>")

html = (
    """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<title>ER-диаграмма — КИМ 09.02.07-5-2027</title>
<style>
@page { size: A3 landscape; margin: 8mm; }
body { margin: 0; background: #0F172A; }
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
