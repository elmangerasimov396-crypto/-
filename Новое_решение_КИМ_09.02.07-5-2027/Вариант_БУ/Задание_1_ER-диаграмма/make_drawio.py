# -*- coding: utf-8 -*-
"""Сборка ER-диаграммы для draw.io (diagrams.net) в файл ER-диаграмма.drawio.

Запуск:  python make_drawio.py
Результат рядом с файлом: ER-диаграмма.drawio — открывается в draw.io
(File -> Open) или перетаскиванием на страницу app.diagrams.net.

Сущности, поля и связи берутся из make_er.py (те же данные, что у HTML-
и PDF-версий), поэтому все три диаграммы одинаковые. Каждая таблица
в draw.io — swimlane с градиентной шапкой, поля — отдельными строками-
ячейками, связи — ортогональными линиями от поля к полю с подписью 1:N
и точками излома из тех же маршрутов, что в make_er.py.
"""
import os
import sys
import datetime
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_er as er

DRAWIO_OUT = os.path.join(HERE, "ER-диаграмма.drawio")

PK_RED, FK_GREEN = "#b91c1c", "#047857"
PK_BG, FK_BG = "#fee2e2", "#d1fae5"


def row_label(name, ftype, mark):
    """HTML-подпись строки поля: имя, тип и пометка PK/FK справа."""
    color = PK_RED if mark == "PK" else (FK_GREEN if mark == "FK" else "#0f172a")
    weight = "700" if mark else "400"
    pill = ""
    if mark:
        bg = PK_BG if mark == "PK" else FK_BG
        pill = (f'<span style="color:{color};font-weight:700;background:{bg};'
                f'border-radius:8px;padding:1px 7px">{mark}</span>')
    return ('<div style="display:flex;justify-content:space-between;align-items:center;width:100%">'
            f'<span><span style="color:{color};font-weight:{weight}">{name}</span>'
            f'<span style="color:#64748b"> · {ftype}</span></span>{pill}</div>')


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
        attrs = {"id": cid, "value": value, "style": style, "vertex": vertex, "parent": parent}
        if source:
            attrs["source"] = source
        if target:
            attrs["target"] = target
        if vertex != "1":
            attrs["edge"] = "1"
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
    cell("bg", "", "rounded=0;fillColor=#f8fafc;strokeColor=none;", x=0, y=0,
         w=er.CANVAS_W, h=er.CANVAS_TOP)
    cell("top_strip", "",
         "rounded=0;fillColor=#2563eb;gradientColor=#7c3aed;gradientDirection=east;strokeColor=none;",
         x=0, y=0, w=er.CANVAS_W, h=10)

    # Таблицы: swimlane (шапка с названием) + строки полей внутри.
    for ent in er.ENTITIES:
        eid = f"ent_{ent.key}"
        height = er.HEAD_H + er.ROW_H * len(ent.fields)
        style = ("swimlane;html=1;rounded=1;arcSize=6;startSize=38;"
                 "fillColor=#1e3a8a;gradientColor=#7c3aed;gradientDirection=east;"
                 "swimlaneFillColor=#ffffff;strokeColor=#334155;strokeWidth=1.2;"
                 "fontColor=#ffffff;fontFamily=Segoe UI;fontSize=12;fontStyle=1;"
                 "align=left;verticalAlign=middle;spacingLeft=8;whiteSpace=wrap;"
                 "overflow=hidden;dropShadow=1;collapsible=0;")
        cell(eid, ent.title, style, x=ent.x, y=ent.y + er.TITLE_SHIFT,
             w=ent.w, h=height)
        for i, (name, ftype, mark) in enumerate(ent.fields):
            fill = "#f1f5f9" if i % 2 == 1 else "#ffffff"
            rstyle = ("text;html=1;strokeColor=#e2e8f0;strokeWidth=1;"
                      f"fillColor={fill};align=left;verticalAlign=middle;"
                      "spacingLeft=6;spacingRight=6;whiteSpace=wrap;overflow=hidden;"
                      "fontFamily=Consolas;fontSize=11;")
            cell(f"{ent.key}_r{i}", row_label(name, ftype, mark), rstyle,
                 parent=eid, x=0, y=er.HEAD_H + i * er.ROW_H, w=ent.w, h=er.ROW_H)

    # Поиск ячеек полей по точкам на краях блоков (для концов связей).
    right_at, left_at = {}, {}
    for ent in er.ENTITIES:
        for i in range(len(ent.fields)):
            y = er.row_y(ent.key, i)
            right_at[(ent.x + ent.w, y)] = (f"{ent.key}_r{i}", 1)
            left_at[(ent.x, y)] = (f"{ent.key}_r{i}", 0)

    def endpoint(pt, prefer_right):
        forest = (right_at, left_at) if prefer_right else (left_at, right_at)
        for table in forest:
            if pt in table:
                return table[pt]
        raise KeyError(f"Не нашлась ячейка поля для точки {pt}")

    # Связи: ортогональные линии от поля к полю, точки излома — из ROUTES.
    for n, (label, (color, dash), pts) in enumerate(er.ROUTES):
        src_id, exit_x = endpoint(pts[0], prefer_right=True)
        dst_id, entry_x = endpoint(pts[-1], prefer_right=False)
        dashed = ";dashed=1;dashPattern=5 4" if dash else ""
        style = ("edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;"
                 "jettySize=auto;html=1;strokeWidth=1.6;endArrow=none;startArrow=none;"
                 f"strokeColor={color}{dashed};fontFamily=Segoe UI;fontSize=10;"
                 f"fontColor={color};labelBackgroundColor=#ffffff;"
                 f"exitX={exit_x};exitY=0.5;entryX={entry_x};entryY=0.5;")
        cell(f"edge_{n}", label, style, vertex="0", source=src_id, target=dst_id,
             points=pts[1:-1])

    return model


def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    mxfile = ET.Element("mxfile", {
        "host": "app.diagrams.net", "modified": stamp,
        "agent": "make_drawio.py", "version": "24.7.5", "type": "device",
    })
    diagram = ET.SubElement(mxfile, "diagram", {"id": "task1-er", "name": "ER-диаграмма"})
    diagram.append(build_model())
    tree = ET.ElementTree(mxfile)
    ET.indent(tree, space="  ")
    tree.write(DRAWIO_OUT, encoding="utf-8", xml_declaration=True)
    print("СОЗДАНО:", DRAWIO_OUT, os.path.getsize(DRAWIO_OUT))


if __name__ == "__main__":
    main()
