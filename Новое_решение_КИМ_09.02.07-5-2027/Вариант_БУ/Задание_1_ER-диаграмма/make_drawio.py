# -*- coding: utf-8 -*-
"""Сборка ER-диаграммы для draw.io (diagrams.net) в файл ER-диаграмма.drawio.

Запуск:  python make_drawio.py
Результат рядом с файлом: ER-диаграмма.drawio — открывается в draw.io
(File -> Open) или перетаскиванием на страницу app.diagrams.net.

Файл намеренно сделан простым и совместимым: каждая таблица — один
блок со скруглёнными углами и HTML-содержимым (шапка таблицы и строки
полей внутри), связи — ортогональные линии между блоками с подписью
1:N и точками излома из маршрутов make_er.py. Сущности, поля и связи
берутся из make_er.py (те же данные, что у HTML- и PDF-версий).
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

PK_RED, FK_GREEN = "#b91c1c", "#047857"
PK_BG, FK_BG = "#fee2e2", "#d1fae5"
HEADER_H = 36


def entity_height(ent):
    return HEADER_H + er.ROW_H * len(ent.fields)


def entity_label(ent):
    """HTML-содержимое блока таблицы: градиентная шапка и строки полей."""
    rows = []
    for i, (name, ftype, mark) in enumerate(ent.fields):
        color = PK_RED if mark == "PK" else (FK_GREEN if mark == "FK" else "#0f172a")
        weight = "700" if mark else "400"
        pill = ""
        if mark:
            bg = PK_BG if mark == "PK" else FK_BG
            pill = (f'<span style="color:{color};font-weight:700;background:{bg};'
                    f'border-radius:8px;padding:1px 7px">{mark}</span>')
        row_bg = "#f1f5f9" if i % 2 == 1 else "#ffffff"
        rows.append(
            f'<div style="display:flex;justify-content:space-between;align-items:center;'
            f'padding:3px 8px;background:{row_bg};border-top:1px solid #e2e8f0">'
            f'<span><span style="color:{color};font-weight:{weight}">{escape(name)}</span>'
            f'<span style="color:#64748b"> · {escape(ftype)}</span></span>{pill}</div>')
    return ('<div style="border-radius:6px;overflow:hidden;text-align:left">'
            '<div style="background:linear-gradient(90deg,#1e3a8a,#2563eb,#7c3aed);'
            f'color:#ffffff;font-weight:700;font-size:12px;padding:8px">{escape(ent.title)}</div>'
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

    def cell(cid, value="", style="", vertex="1", parent="1",
             source="", target="", x=None, y=None, w=None, h=None, points=None):
        attrs = {"id": cid, "value": value, "style": style, "parent": parent}
        if source or target:
            attrs["edge"] = "1"
            attrs["source"] = source
            attrs["target"] = target
        else:
            attrs["vertex"] = vertex
        c = ET.SubElement(root, "mxCell", attrs)
        geo_attrs = {"x": str(x), "y": str(y), "width": str(w), "height": str(h)} \
            if x is not None else {"relative": "1", "as": "geometry"}
        geo = ET.SubElement(c, "mxGeometry", geo_attrs)
        if points:
            arr = ET.SubElement(geo, "Array", {"as": "points"})
            for px, py in points:
                ET.SubElement(arr, "mxPoint", {"x": str(px), "y": str(py)})
        return c

    # Полотно и верхняя градиентная полоса (как на HTML/PDF-листе).
    cell("bg", "", "rounded=0;fillColor=#f8fafc;strokeColor=none;strokeWidth=0;",
         x=0, y=0, w=er.CANVAS_W, h=er.CANVAS_TOP)
    cell("top_strip", "",
         "rounded=0;fillColor=#2563eb;gradientColor=#7c3aed;gradientDirection=east;strokeColor=none;strokeWidth=0;",
         x=0, y=0, w=er.CANVAS_W, h=10)

    # Таблицы: по одному блоку на сущность.
    for ent in er.ENTITIES:
        style = ("rounded=1;arcSize=6;whiteSpace=wrap;html=1;fillColor=#ffffff;"
                 "strokeColor=#94a3b8;strokeWidth=1.2;verticalAlign=top;align=left;"
                 "spacingLeft=0;spacingRight=0;spacingTop=0;spacingBottom=0;"
                 "overflow=hidden;dropShadow=1;fontFamily=Arial;")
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

    # Связи: ортогональные линии между блоками, точки излома — из ROUTES.
    for n, (label, (color, dash), pts) in enumerate(er.ROUTES):
        src_id, exit_x, exit_y = endpoint(pts[0], prefer_right=True)
        dst_id, entry_x, entry_y = endpoint(pts[-1], prefer_right=False)
        dashed = ";dashed=1" if dash else ""
        style = ("edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;"
                 "jettySize=auto;html=1;strokeWidth=1.6;endArrow=none;startArrow=none;"
                 f"strokeColor={color}{dashed};fontFamily=Arial;fontSize=10;"
                 f"fontColor={color};labelBackgroundColor=#ffffff;"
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
