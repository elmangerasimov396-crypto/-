# -*- coding: utf-8 -*-
"""Сборка Документация_API.docx из шаблона «Шаблон_Приложение_3.docx».

Структура шаблона (заголовки, таблицы) сохраняется: скрипт заполняет
ячейки таблиц, добавляет примеры после таблиц и оформляет документ
единым дизайном — синие шапки таблиц, заливки заголовков и блоков
кода, подвал. Запуск:  python make_api_doc.py
"""
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "Шаблон_Приложение_3.docx")
RESULT = os.path.join(HERE, "Документация_API.docx")

BASE_URL = "http://localhost:3007"
ERROR_500_BODY = '{"error": "Ошибка подключения к базе данных"}'


def fill_cell(cell, text, bold=False, size=10.5):
    """Кладёт текст в ячейку одним абзацем, перенося строки переводами на новые run."""
    paragraph = cell.paragraphs[0]
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    for run in list(paragraph.runs):
        run._element.getparent().remove(run._element)
    for index, line in enumerate(str(text).split("\n")):
        if index:
            paragraph.add_run().add_break()
        run = paragraph.add_run(line)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.bold = bold
    paragraph.paragraph_format.space_after = Pt(2)


def put_text(doc, text, bold=False, size=12, align="justify", after=4, before=0):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.line_spacing = 1.15
    paragraph.alignment = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
    }[align]
    run = paragraph.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    return paragraph


def put_code(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.5)
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9.5)


doc = Document(TEMPLATE)

# Заголовок документа (первый абзац шаблона).
heading = doc.paragraphs[0]
for run in list(heading.runs):
    run._element.getparent().remove(run._element)
title_run = heading.add_run("Документация на сервис заметок")
title_run.bold = True
title_run.font.name = "Times New Roman"
title_run.font.size = Pt(16)
heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

put_text(doc, f"Сервис из задания 5 · КИМ 09.02.07-5-2027, вариант БУ · адрес: {BASE_URL}",
         size=10.5, align="center", after=8)

methods_table, codes_table = doc.tables[0], doc.tables[1]

# Таблица метода: адрес, параметры, назначение и формат ответа.
fill_cell(methods_table.cell(0, 1), BASE_URL, bold=True, size=11)
for col, caption in enumerate(["Название метода", "Параметры", "Описание метода", "Формат ответа"]):
    fill_cell(methods_table.cell(1, col), caption, bold=True)
fill_cell(methods_table.cell(2, 0), "GET /api/notes", bold=True)
fill_cell(methods_table.cell(2, 1),
          "id — необязательно; положительное целое число, номер заметки для выборки одной записи\n"
          "limit — необязательно; положительное целое число, предел числа записей (если не задан — 100)")
fill_cell(methods_table.cell(2, 2),
          "Отдаёт заметки из базы в обработанном виде: для каждой записи возвращаются id, "
          "title_user (заголовок и логин автора через « - »), content (текст заметки без изменений) "
          "и formatted_date (дата создания в формате ДД.ММ.ГГГГ). Если подходящих записей нет, "
          "возвращается пустой массив []. Неверные параметры приводят к ответу 400, "
          "внутренняя ошибка — к ответу 500.")
fill_cell(methods_table.cell(2, 3),
          'application/json\nМассив объектов вида:\n'
          '{ "id": number, "title_user": string, "content": string, "formatted_date": "ДД.ММ.ГГГГ" }')

# Таблица кодов ответов.
for row, (code, meaning) in enumerate([
    ("200 OK", "Запрос выполнен. Тело ответа — массив заметок; массив может быть пустым ([]), когда ничего не найдено."),
    ("400 Bad Request", "Параметры заданы неверно: id или limit не является положительным целым числом. Формат тела: {\"error\": \"сообщение об ошибке\"}."),
    ("500 Internal Server Error", "Серверная ошибка: не удалось подключиться к базе данных или произошло необработанное исключение. Формат тела: " + ERROR_500_BODY + "."),
], start=1):
    fill_cell(codes_table.cell(row, 0), code, bold=True)
    fill_cell(codes_table.cell(row, 1), meaning)

# Примеры: сначала удачные сценарии, потом ошибочные.
put_text(doc, "Примеры запросов и ответов", bold=True, size=14, after=6, before=12)

put_text(doc, "Пример 1. Полный список заметок", bold=True, size=12, after=2)
put_code(doc, f"GET {BASE_URL}/api/notes")
put_text(doc, "Ответ 200 OK:", size=11, after=2)
put_code(doc, """[
  {
    "id": 1,
    "title_user": "Конференция ИТ - user25",
    "content": "Участники конференции обсудили развитие отечественных программных платформ и вопросы перехода на независимый от импорта стек.",
    "formatted_date": "15.03.2027"
  },
  {
    "id": 2,
    "title_user": "Совещание по расписанию - anna_k",
    "content": "Согласовать изменения в расписании занятий на следующую неделю и назначенные аудитории.",
    "formatted_date": "02.04.2027"
  }
]""")

put_text(doc, "Пример 2. Выборка по номеру из параметра id", bold=True, size=12, after=2)
put_code(doc, f"GET {BASE_URL}/api/notes?id=3")
put_text(doc, "Ответ 200 OK:", size=11, after=2)
put_code(doc, """[
  {
    "id": 3,
    "title_user": "Обновление лабораторного стенда - dmitry7",
    "content": "Заменить устаревшее оборудование в лаборатории и проверить доступность удалённого рабочего места.",
    "formatted_date": "09.04.2027"
  }
]""")

put_text(doc, "Пример 3. Запрошена отсутствующая запись", bold=True, size=12, after=2)
put_code(doc, f"GET {BASE_URL}/api/notes?id=999")
put_text(doc, "Ответ 200 OK (пустой массив — корректный ответ, не ошибка):", size=11, after=2)
put_code(doc, "[]")

put_text(doc, "Пример 4. Ошибка в параметре запроса", bold=True, size=12, after=2)
put_code(doc, f"GET {BASE_URL}/api/notes?id=abc")
put_text(doc, "Ответ 400 Bad Request:", size=11, after=2)
put_code(doc, '{"error": "Параметр id указан неверно: ожидается положительное целое число"}')

put_text(doc, "Пример 5. Внутренняя ошибка сервера", bold=True, size=12, after=2)
put_code(doc, f"GET {BASE_URL}/api/notes\nX-Simulate-Error: 1")
put_text(doc, "Ответ 500 Internal Server Error:", size=11, after=2)
put_code(doc, ERROR_500_BODY)

put_text(doc,
         "Пояснение к примеру 5: заголовок X-Simulate-Error существует только для показательной "
         "проверки ветки 500. Без него сервер отвечает этим же кодом при реальной неисправности "
         "базы данных или непредвиденном исключении.",
         size=10.5, after=4, before=6)


# --- Единый дизайн документа (поверх шаблона, тексты не меняются) ---
def _shade_paragraph(paragraph, fill):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def _shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _paint(paragraph, color, bold=None):
    for run in paragraph.runs:
        run.font.color.rgb = color
        if bold is not None:
            run.bold = bold


def apply_design(document):
    navy, blue, grey, white = (RGBColor(0x1F, 0x38, 0x64), RGBColor(0x25, 0x63, 0xEB),
                               RGBColor(0x64, 0x74, 0x8B), RGBColor(0xFF, 0xFF, 0xFF))
    _shade_paragraph(document.paragraphs[0], "1E3A8A")
    _paint(document.paragraphs[0], white, bold=True)
    # Шапки таблиц: тёмно-синяя заливка и белый текст; строки — попеременно.
    for row in document.tables[0].rows[1:2]:
        for cell in row.cells:
            _shade_cell(cell, "1E3A8A")
            for para in cell.paragraphs:
                _paint(para, white, bold=True)
    for cell in document.tables[0].rows[0].cells:
        label = cell.paragraphs[0].text.strip()
        _shade_cell(cell, "1E3A8A" if label == "Базовый URL" else "EAF1FF")
        for para in cell.paragraphs:
            _paint(para, white if label == "Базовый URL" else blue, bold=True)
    for i, row in enumerate(document.tables[1].rows):
        for cell in row.cells:
            if i == 0:
                _shade_cell(cell, "1E3A8A")
                for para in cell.paragraphs:
                    _paint(para, white, bold=True)
            elif i % 2 == 0:
                _shade_cell(cell, "F2F7FF")
    for para in document.paragraphs:
        text = para.text.strip()
        if text == "Коды ответов HTTP":
            _paint(para, blue, bold=True); para.paragraph_format.space_after = Pt(6)
        elif text == "Примеры запросов и ответов":
            _paint(para, white, bold=True); _shade_paragraph(para, "2563EB")
        elif text.startswith("Пример "):
            _paint(para, blue, bold=True); _shade_paragraph(para, "DBEAFE")
        elif text.startswith("Сервис из задания 5"):
            _paint(para, grey)
        elif para.runs and para.runs[0].font.name == "Consolas":
            _shade_paragraph(para, "F1F5F9")
    for section in document.sections:
        footer_p = section.footer.paragraphs[0]
        footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer_p.add_run("КИМ 09.02.07-5-2027 · вариант БУ · ПМ.02 (ИТС-31)")
        run.font.name = "Times New Roman"; run.font.size = Pt(9); run.font.color.rgb = grey


apply_design(doc)

doc.save(RESULT)
print("СОЗДАНО:", RESULT, os.path.getsize(RESULT))
