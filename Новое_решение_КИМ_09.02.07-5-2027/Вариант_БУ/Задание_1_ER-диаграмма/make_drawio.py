# -*- coding: utf-8 -*-
"""Сборка ER-диаграммы для draw.io (diagrams.net) в файл ER-диаграмма.drawio.

Запуск:  python make_drawio.py
Результат рядом с файлом: ER-диаграмма.drawio — открывается в draw.io
(File -> Open) или перетаскиванием на страницу app.diagrams.net.

Диаграмма намеренно простая, без оформления: чёрный текст на белом,
прямоугольные блоки таблиц с названием и полями (тип и пометка PK/FK
обычным текстом), тонкие чёрные ортогональные линии связей 1:N между
блоками. Сущности, поля и связи берутся из make_er.py (те же данные,
что у HTML- и PDF-версий), точки излома линий — из маршрутов ROUTES.
"""
import os
import sys
import datetime
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_er as er

DRAWIO_OUT = os.path.join(HERE, "ER-диаграмма.drawio")


def entity_height(ent):
    return er.HEAD_H + er.ROW_H * len(ent.fields)


def entity_label(ent):
    """HTML-содержимое блока таблицы: название и plain-список полей."""
    rows = []
    for name, ftype, mark in ent.fields:
        suffix = f' <b>{escape(mark)}</b>' if mark else ""
        rows.append(
            f'<div style="height:{er.ROW_H}px;box-sizing:border-box;'
            f'padding:4px 6px">{escape(name)} · {escape(ftype)}{suffix}</div>')
    return ('<div style="text-align:left">'
            f'<div style="height:{er.HEAD_H}px;box-sizing:border-box;text-align:center;'
            'font-weight:700;font-size:12px;padding:10px 4px;'
            f'border-bottom:1px solid #000000">{escape(ent.title)}</div>'
            + "".join(rows) + '</div>')


def build_model():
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
    for ent in er.ENTITIES:
        style = ("rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;"
                 "strokeColor=#000000;strokeWidth=1;verticalAlign=top;align=left;"
                 "spacingLeft=0;spacingRight=0;spacingTop=0;spacingBottom=0;"
                 "overflow=hidden;fontFamily=Arial;fontSize=11;fontColor=#000000;")
        cell(f"ent_{ent.key}", entity_label(ent), style,
             x=ent.x, y=ent.y + er.TITLE_SHIFT, w=ent.w, h=entity_height(ent))

    # Поиск блока и доли высоты по точке строки поля на краю блока.
    def endpoint(pt, prefer_right):
        candidates = []
        for ent in er.ENTITIES:
            for i in range(len(ent.fields)):
                if er.row_y(ent.key, i) != pt[1]:
                    continue
                if pt[0] == ent.x:
                    candidates.append((0, ent))
                if pt[0] == ent.x + ent.w:
                    candidates.append((1, ent))
        if not candidates:
            raise KeyError(f"Не нашлась таблица для точки {pt}")
        want = 1 if prefer_right else 0
        side, ent = next((c for c in candidates if c[0] == want), candidates[0])
        y0 = ent.y + er.TITLE_SHIFT
        frac = (pt[1] - y0) / entity_height(ent)
        return f"ent_{ent.key}", side, round(frac, 4)

    # Связи: тонкие чёрные ортогональные линии, точки излома — из ROUTES.
    for n, (label, (_color, _dash), pts) in enumerate(er.ROUTES):
        src_id, exit_x, exit_y = endpoint(pts[0], prefer_right=True)
        dst_id, entry_x, entry_y = endpoint(pts[-1], prefer_right=False)
        style = ("edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;"
                 "jettySize=auto;html=1;strokeWidth=1;endArrow=none;startArrow=none;"
                 "strokeColor=#000000;fontFamily=Arial;fontSize=10;"
                 "fontColor=#000000;labelBackgroundColor=#ffffff;"
                 f"exitX={exit_x};exitY={exit_y};entryX={entry_x};entryY={entry_y};")
        cell(f"edge_{n}", label, style, source=src_id, target=dst_id,
             points=pts[1:-1])

    return model


def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    mxfile = ET.Element("mxfile", {
        "host": "app.diagrams.net", "modified": stamp,
        "agent": "make_drawio.py", "version": "24.7.5", "type": "device",
    })
    diagram = ET.SubElement(mxfile, "diagram", {"id": "task1-er", "name": "ER-diagram"})
    diagram.append(build_model())
    tree = ET.ElementTree(mxfile)
    ET.indent(tree, space="  ")
    tree.write(DRAWIO_OUT, encoding="utf-8", xml_declaration=True)
    print("СОЗДАНО:", DRAWIO_OUT, os.path.getsize(DRAWIO_OUT))


if __name__ == "__main__":
    main()
