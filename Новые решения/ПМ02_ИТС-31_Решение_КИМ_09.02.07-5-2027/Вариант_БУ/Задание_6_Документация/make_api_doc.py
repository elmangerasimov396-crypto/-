# -*- coding: utf-8 -*-
"""Заполнение шаблона Приложения 3 — документация API задания 5."""

import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH

BASE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(BASE, "Шаблон_Приложение_3.docx")
OUT = os.path.join(BASE, "Документация_API.docx")


def set_cell(cell, text, bold=False, size=10.5):
    # Оставляем первый абзац, остальные удаляем
    p = cell.paragraphs[0]
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    lines = str(text).split("\n")
    for i, line in enumerate(lines):
        if i > 0:
            p.add_run().add_break()
        run = p.add_run(line)
        run.font.name = "Cambria" if bold else "Calibri"
        run.font.size = Pt(size)
        run.bold = bold
        run.font.color.rgb = RGBColor(0x43, 0x38, 0xCA) if bold else RGBColor(0x1E, 0x29, 0x3B)
    p.paragraph_format.space_after = Pt(2)


def add_text(doc, text, bold=False, size=12, align="justify", after=4, before=0, font="Calibri"):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.line_spacing = 1.15
    p.alignment = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
    }[align]
    r = p.add_run(text)
    r.font.name = ("Cambria" if bold else font)
    r.font.size = Pt(size)
    r.bold = bold
    r.font.color.rgb = RGBColor(0x43, 0x38, 0xCA) if bold else RGBColor(0x1E, 0x29, 0x3B)
    return p


def add_code(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text)
    r.font.name = "Courier New"
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    _pPr = p._p.get_or_add_pPr()
    _shd = OxmlElement("w:shd")
    _shd.set(qn("w:val"), "clear")
    _shd.set(qn("w:color"), "auto")
    _shd.set(qn("w:fill"), "EEF2FF")
    _pPr.append(_shd)


doc = Document(TPL)

# Переоформление унаследованных абзацев шаблона под новый стиль (текст не меняется)
for _para in doc.paragraphs:
    for _run in _para.runs:
        if _run.font.name == "Times New Roman":
            _run.font.name = "Cambria" if _run.bold else "Calibri"
        _run.font.color.rgb = (
            RGBColor(0x43, 0x38, 0xCA) if _run.bold else RGBColor(0x1E, 0x29, 0x3B)
        )

# Заголовок
p0 = doc.paragraphs[0]
for r in list(p0.runs):
    r._element.getparent().remove(r._element)
run = p0.add_run("Документация API сервиса заметок")
run.bold = True
run.font.name = "Cambria"
run.font.size = Pt(16)
p0.alignment = WD_ALIGN_PARAGRAPH.CENTER

add_text(
    doc,
    "КИМ 09.02.07-5-2027, вариант БУ, задание 5. Базовый URL: http://localhost:3005",
    size=10.5,
    align="center",
    after=8,
)

t0, t1 = doc.tables[0], doc.tables[1]
set_cell(t0.cell(0, 1), "http://localhost:3005", bold=True, size=11)
set_cell(t0.cell(1, 0), "Название метода", bold=True)
set_cell(t0.cell(1, 1), "Параметры", bold=True)
set_cell(t0.cell(1, 2), "Описание метода", bold=True)
set_cell(t0.cell(1, 3), "Формат ответа", bold=True)
set_cell(t0.cell(2, 0), "GET /api/notes", bold=True, size=10.5)
set_cell(
    t0.cell(2, 1),
    "id — необязательный, положительное целое число; фильтр по идентификатору заметки\nlimit — необязательный, положительное целое число; максимальное количество записей (по умолчанию 100)",
)
set_cell(
    t0.cell(2, 2),
    "Возвращает список заметок из базы данных. Для каждой записи формируются поля: id; title_user — конкатенация «title - login»; content — без изменений; formatted_date — дата создания в формате ДД.ММ.ГГГГ. Если записей нет, возвращается пустой массив []. При некорректных параметрах — 400; при внутренней ошибке — 500.",
)
set_cell(
    t0.cell(2, 3),
    'application/json\nМассив объектов:\n{ "id": number, "title_user": string, "content": string, "formatted_date": "ДД.ММ.ГГГГ" }',
)

codes = [
    (
        "200 OK",
        "Успешный запрос. Возвращён массив заметок; если подходящих записей нет — пустой массив [].",
    ),
    (
        "400 Bad Request",
        'Некорректный запрос: параметр id или limit не является положительным целым числом. Тело ответа: {"error": "текст ошибки"}.',
    ),
    (
        "500 Internal Server Error",
        'Внутренняя ошибка сервера (сбой подключения к БД, необработанное исключение). Тело ответа: {"error": "Ошибка подключения к базе данных"}.',
    ),
]
for i, (code, desc) in enumerate(codes, start=1):
    set_cell(t1.cell(i, 0), code, bold=True)
    set_cell(t1.cell(i, 1), desc)

# Примеры
add_text(doc, "Примеры запросов и ответов", bold=True, size=14, after=6, before=12)

add_text(doc, "1. Успешный запрос — получение всех заметок", bold=True, size=12, after=2)
add_code(doc, "GET http://localhost:3005/api/notes")
add_text(doc, "Ответ 200 OK:", size=11, after=2)
add_code(
    doc,
    """[
  {
    "id": 1,
    "title_user": "Конференция ИТ - user25",
    "content": "Обсуждение вопросов интеграции информационных систем и импортозамещения ПО.",
    "formatted_date": "15.03.2027"
  },
  {
    "id": 2,
    "title_user": "Планирование спринта - user01",
    "content": "Согласовать задачи на следующую итерацию и распределить роли в команде.",
    "formatted_date": "18.03.2027"
  }
]""",
)

add_text(doc, "2. Запрос с фильтром по идентификатору", bold=True, size=12, after=2)
add_code(doc, "GET http://localhost:3005/api/notes?id=2")
add_text(doc, "Ответ 200 OK:", size=11, after=2)
add_code(
    doc,
    """[
  {
    "id": 2,
    "title_user": "Планирование спринта - user01",
    "content": "Согласовать задачи на следующую итерацию и распределить роли в команде.",
    "formatted_date": "18.03.2027"
  }
]""",
)

add_text(doc, "3. Запрос, по которому данные не найдены", bold=True, size=12, after=2)
add_code(doc, "GET http://localhost:3005/api/notes?id=999")
add_text(doc, "Ответ 200 OK (пустой массив — корректный ответ, не ошибка):", size=11, after=2)
add_code(doc, "[]")

add_text(doc, "4. Ошибочный запрос — некорректный тип параметра", bold=True, size=12, after=2)
add_code(doc, "GET http://localhost:3005/api/notes?id=abc")
add_text(doc, "Ответ 400 Bad Request:", size=11, after=2)
add_code(doc, '{"error": "Параметр id должен быть положительным целым числом"}')

add_text(doc, "5. Внутренняя ошибка сервера", bold=True, size=12, after=2)
add_code(doc, "GET http://localhost:3005/api/notes\nX-Simulate-Error: 1")
add_text(doc, "Ответ 500 Internal Server Error:", size=11, after=2)
add_code(doc, '{"error": "Ошибка подключения к базе данных"}')

add_text(
    doc,
    "Примечание: заголовок X-Simulate-Error используется только для проверки обработки внутренней ошибки в тестах; в штатной работе сервер возвращает 500 при реальном сбое подключения к БД или необработанном исключении.",
    size=10.5,
    after=4,
    before=6,
)


# Заливка шапок таблиц (визуальное оформление, текст не меняется)
def _shade(cell, hex_color):
    _tcPr = cell._tc.get_or_add_tcPr()
    _shd = OxmlElement("w:shd")
    _shd.set(qn("w:val"), "clear")
    _shd.set(qn("w:color"), "auto")
    _shd.set(qn("w:fill"), hex_color)
    _tcPr.append(_shd)


for _t in (t0, t1):
    for _ci, _cell in enumerate(_t.rows[0].cells):
        _shade(_cell, "4F46E5")
        for _para in _cell.paragraphs:
            for _run in _para.runs:
                _run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for _ri, _row in enumerate(_t.rows):
        if _ri == 0:
            continue
        for _cell in _row.cells:
            _shade(_cell, "EEF2FF" if _ri % 2 == 0 else "FFFFFF")

doc.save(OUT)
print("СОЗДАНО:", OUT, os.path.getsize(OUT))
