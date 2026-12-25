# -*- coding: utf-8 -*-
"""Сборка ER-диаграмм для draw.io (diagrams.net): ER-диаграмма.drawio
и русская версия ER-диаграмма-RU.drawio.

Запуск:  python make_drawio.py
Результаты рядом с файлом: оба .drawio открываются в draw.io
(File -> Open) или перетаскиванием на страницу app.diagrams.net.

Файлы намеренно простые: чёрный текст на белом, прямоугольные блоки
таблиц с названием и полями, тонкие чёрные ортогональные линии связей
1:N между блоками. Сущности, поля, расстановка блоков и точки излома
линий берутся из make_er.py (те же данные, что у HTML- и PDF-версий);
русская версия повторяет названия таблиц/полей и типы INT/STR/NUM,
но с той же аккуратной расстановкой и без пересечений линий с блоками.
"""
import os
import sys
import datetime
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_er as er

EN_OUT = os.path.join(HERE, "ER-диаграмма.drawio")
RU_OUT = os.path.join(HERE, "ER-диаграмма-RU.drawio")

# --- английская версия: данные как есть в make_er.py -------------------
EN_ENTITIES = [
    (e.key, e.title, e.x, e.y + er.TITLE_SHIFT, e.w, e.fields)
    for e in er.ENTITIES
]
EN_ROUTES = [
    (label, False, pts) for label, (_color, _dash), pts in er.ROUTES
]

# Позиции блоков (x, y, w) — общие для обеих версий.
POS = {e.key: (e.x, e.y + er.TITLE_SHIFT, e.w) for e in er.ENTITIES}


def ry(key, idx):
    return POS[key][1] + er.HEAD_H + idx * er.ROW_H + er.ROW_H // 2


def rgt(key, idx):
    x, _y, w = POS[key]
    return (x + w, ry(key, idx))


def lft(key, idx):
    return (POS[key][0], ry(key, idx))


# --- русская версия: названия и порядок полей как в приложенном PDF ----
RU_FIELDS = {
    "meas": ("Единицы_измерения", [
        ("ID_единицы_измерения", "INT", "PK"),
        ("Наименование", "STR", ""),
    ]),
    "nom": ("Номенклатура", [
        ("ID_позиции", "INT", "PK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Артикул", "STR", ""),
        ("Наименование", "STR", ""),
        ("Код_производства", "STR", ""),
        ("Вид_позиции", "STR", ""),
    ]),
    "price": ("Расценки", [
        ("ID_расценки", "INT", "PK"),
        ("ID_позиции", "INT", "FK"),
        ("Дата_действия", "STR", ""),
        ("Валюта", "STR", ""),
        ("Цена_за_единицу", "NUM", ""),
    ]),
    "comp": ("Состав_изделия", [
        ("ID_строки_спецификации", "INT", "PK"),
        ("ID_изделия", "INT", "FK"),
        ("ID_компонента", "INT", "FK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Норма_времени", "NUM", ""),
        ("Количество", "NUM", ""),
        ("Вид_строки", "STR", ""),
    ]),
    "partner": ("Контрагенты", [
        ("ID_контрагента", "INT", "PK"),
        ("ИНН", "STR", ""),
        ("Наименование", "STR", ""),
        ("Роль_контрагента", "STR", ""),
        ("Адрес", "STR", ""),
        ("Телефон", "STR", ""),
        ("Код_источника", "STR", ""),
    ]),
    "buyer": ("Заказ_покупателя", [
        ("ID_заказа_покупателя", "INT", "PK"),
        ("ID_исполнителя", "INT", "FK"),
        ("ID_покупателя", "INT", "FK"),
        ("Номер_документа", "STR", ""),
        ("Сумма_документа", "NUM", ""),
        ("Дата_документа", "STR", ""),
    ]),
    "work": ("Заказ_на_производство", [
        ("ID_заказа_на_производство", "INT", "PK"),
        ("ID_изделия", "INT", "FK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Дата_начала", "STR", ""),
        ("Номер_документа", "STR", ""),
        ("Количество", "NUM", ""),
        ("Подразделение", "STR", ""),
    ]),
    "mat": ("Расход_материалов", [
        ("ID_строки_расхода", "INT", "PK"),
        ("ID_заказа_на_производство", "INT", "FK"),
        ("ID_позиции", "INT", "FK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Количество", "NUM", ""),
    ]),
    "ops": ("Технологические_операции", [
        ("ID_строки_операции", "INT", "PK"),
        ("ID_заказа_на_производство", "INT", "FK"),
        ("ID_операции", "INT", "FK"),
        ("ID_единицы_измерения", "INT", "FK"),
        ("Количество", "NUM", ""),
    ]),
    "lines": ("Строка_заказа_покупателя", [
        ("ID_строки_заказа", "INT", "PK"),
        ("ID_заказа_покупателя", "INT", "FK"),
        ("ID_позиции", "INT", "FK"),
        ("Сумма_скидки", "NUM", ""),
        ("Цена_за_единицу", "NUM", ""),
        ("Сумма_строки", "NUM", ""),
        ("Количество", "NUM", ""),
    ]),
}
RU_ENTITIES = [
    (key, title, POS[key][0], POS[key][1], POS[key][2], fields)
    for key, (title, fields) in RU_FIELDS.items()
]

# Связи русской версии: (подпись, пунктир?, ломаная). Пунктиром — ссылки
# на справочник единиц измерения, остальное — сплошные линии.
RU_ROUTES = [
    ("1:М", True, [rgt("meas", 0), (448, ry("meas", 0)), (448, ry("nom", 1)), rgt("nom", 1)]),
    ("1:М", True, [rgt("meas", 1), (466, ry("meas", 1)), (466, ry("comp", 3)), lft("comp", 3)]),
    ("1:М", False, [rgt("nom", 3), (484, ry("nom", 3)), (484, ry("price", 1)), rgt("price", 1)]),
    ("1:М (изделие)", False, [rgt("nom", 0), (502, ry("nom", 0)), (502, ry("comp", 1)), lft("comp", 1)]),
    ("1:М (компонент)", False, [rgt("nom", 0), (520, ry("nom", 0)), (520, ry("comp", 2)), lft("comp", 2)]),
    ("1:М", False, [rgt("partner", 0), (538, ry("partner", 0)), (538, ry("buyer", 1)), lft("buyer", 1)]),
    ("1:М", False, [rgt("partner", 0), (556, ry("partner", 0)), (556, ry("buyer", 2)), lft("buyer", 2)]),
    ("1:М", False, [rgt("buyer", 0), (1078, ry("buyer", 0)), (1078, ry("lines", 1)), lft("lines", 1)]),
    ("1:М", False, [rgt("nom", 0), (574, ry("nom", 0)), (574, 1012), (1132, 1012), (1132, ry("lines", 2)), lft("lines", 2)]),
    ("1:М", False, [rgt("nom", 0), (592, ry("nom", 0)), (592, ry("work", 1)), lft("work", 1)]),
    ("1:М", False, [rgt("nom", 0), (610, ry("nom", 0)), (610, 62), (1150, 62), (1150, ry("mat", 2)), lft("mat", 2)]),
    ("1:М", False, [rgt("nom", 0), (628, ry("nom", 0)), (628, 1040), (1168, 1040), (1168, ry("ops", 2)), lft("ops", 2)]),
    ("1:М", False, [rgt("work", 0), (1096, ry("work", 0)), (1096, ry("mat", 1)), lft("mat", 1)]),
    ("1:М", False, [rgt("work", 0), (1114, ry("work", 0)), (1114, ry("ops", 1)), lft("ops", 1)]),
    ("1:М", True, [lft("meas", 0), (14, ry("meas", 0)), (14, 1028), (610, 1028), (610, ry("work", 2)), lft("work", 2)]),
    ("1:М", True, [lft("meas", 1), (22, ry("meas", 1)), (22, 1064), (1186, 1064), (1186, ry("mat", 3)), lft("mat", 3)]),
    ("1:М", True, [lft("meas", 1), (8, ry("meas", 1)), (8, 1052), (1204, 1052), (1204, ry("ops", 3)), lft("ops", 3)]),
]


def entity_height(fields):
    return er.HEAD_H + er.ROW_H * len(fields)


def entity_label(title, fields):
    """HTML-содержимое блока таблицы: название и plain-список полей."""
    rows = []
    for name, ftype, mark in fields:
        suffix = f' <b>{escape(mark)}</b>' if mark else ""
        rows.append(
            f'<div style="height:{er.ROW_H}px;box-sizing:border-box;'
            f'padding:4px 6px">{escape(name)} · {escape(ftype)}{suffix}</div>')
    return ('<div style="text-align:left">'
            f'<div style="height:{er.HEAD_H}px;box-sizing:border-box;text-align:center;'
            'font-weight:700;font-size:12px;padding:10px 4px;'
            f'border-bottom:1px solid #000000">{escape(title)}</div>'
            + "".join(rows) + '</div>')


def build_model(entities, routes):
    model = ET.Element("mxGraphModel", {
        "dx": str(er.CANVAS_W), "dy": str(er.CANVAS_TOP),
        "grid": "1", "gridSize": "10", "guides": "1", "tooltips": "1",
        "connect": "1", "arrows": "1", "fold": "1", "page": "1",
        "pageScale": "1", "pageWidth": str(er.CANVAS_W),
        "pageHeight": str(er.CANVAS_TOP), "math": "0", "shadow": "0",
    })
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

    def cell(cid, value="", style="", parent="1",
             source="", target="", x=None, y=None, w=None, h=None, points=None):
        attrs = {"id": cid, "value": value, "style": style, "parent": parent}
        if source or target:
            attrs["edge"] = "1"
            attrs["source"] = source
            attrs["target"] = target
        else:
            attrs["vertex"] = "1"
        c = ET.SubElement(root, "mxCell", attrs)
        # as="geometry" обязателен: без него draw.io не читает геометрию
        # вершин, и блоки таблиц не отрисовываются (видны только линии).
        geo_attrs = {"x": str(x), "y": str(y), "width": str(w), "height": str(h),
                     "as": "geometry"} \
            if x is not None else {"relative": "1", "as": "geometry"}
        geo = ET.SubElement(c, "mxGeometry", geo_attrs)
        if points:
            arr = ET.SubElement(geo, "Array", {"as": "points"})
            for px, py in points:
                ET.SubElement(arr, "mxPoint", {"x": str(px), "y": str(py)})
        return c

    # Таблицы: по одному белому прямоугольному блоку на сущность.
    for key, title, x, y, w, fields in entities:
        style = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;"
                 "strokeColor=#000000;strokeWidth=1;verticalAlign=top;align=left;"
                 "spacingLeft=0;spacingRight=0;spacingTop=0;spacingBottom=0;"
                 "overflow=hidden;fontFamily=Arial;fontSize=11;fontColor=#000000;")
        cell(f"ent_{key}", entity_label(title, fields), style,
             x=x, y=y, w=w, h=entity_height(fields))

    # Поиск блока и доли высоты по точке строки поля на краю блока.
    def endpoint(pt, prefer_right):
        candidates = []
        for key, _title, x, y, w, fields in entities:
            for i in range(len(fields)):
                if y + er.HEAD_H + i * er.ROW_H + er.ROW_H // 2 != pt[1]:
                    continue
                if pt[0] == x:
                    candidates.append((0, key, x, y, fields))
                if pt[0] == x + w:
                    candidates.append((1, key, x, y, fields))
        if not candidates:
            raise KeyError(f"Не нашлась таблица для точки {pt}")
        want = 1 if prefer_right else 0
        side, key, _x, y0, fields = next(
            (c for c in candidates if c[0] == want), candidates[0])
        frac = (pt[1] - y0) / entity_height(fields)
        return f"ent_{key}", side, round(frac, 4)

    # Связи: тонкие чёрные ортогональные линии, точки излома — из маршрутов.
    for n, (label, dashed, pts) in enumerate(routes):
        src_id, exit_x, exit_y = endpoint(pts[0], prefer_right=True)
        dst_id, entry_x, entry_y = endpoint(pts[-1], prefer_right=False)
        dash = ";dashed=1" if dashed else ""
        style = ("edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;"
                 "jettySize=auto;html=1;strokeWidth=1;endArrow=none;startArrow=none;"
                 f"strokeColor=#000000{dash};fontFamily=Arial;fontSize=10;"
                 "fontColor=#000000;labelBackgroundColor=#ffffff;"
                 f"exitX={exit_x};exitY={exit_y};entryX={entry_x};entryY={entry_y};")
        cell(f"edge_{n}", label, style, source=src_id, target=dst_id,
             points=pts[1:-1])

    return model


def write_drawio(path, entities, routes):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    mxfile = ET.Element("mxfile", {
        "host": "app.diagrams.net", "modified": stamp,
        "agent": "make_drawio.py", "version": "24.7.5", "type": "device",
    })
    diagram = ET.SubElement(mxfile, "diagram", {"id": "task1-er", "name": "ER-diagram"})
    diagram.append(build_model(entities, routes))
    tree = ET.ElementTree(mxfile)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)
    print("СОЗДАНО:", path, os.path.getsize(path))


def main():
    write_drawio(EN_OUT, EN_ENTITIES, EN_ROUTES)
    write_drawio(RU_OUT, RU_ENTITIES, RU_ROUTES)


if __name__ == "__main__":
    main()
