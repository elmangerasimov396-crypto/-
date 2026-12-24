# -*- coding: utf-8 -*-
"""Перенос контрагентов из «Заказчики.json» в business_partners.

В исходном файле адрес записан в поле `addres` (с одной d) — скрипт читает
именно это имя и пишет значение в address_text новой схемы. Пустые ИНН,
адреса и телефоны превращаются в NULL, повторный импорт обновляет строки
по ключу source_ref, а не плодит дубли.
"""
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_FILE = HERE / "kim_09_02_07.db"
CUSTOMERS_JSON = HERE.parent / "Исходные_данные" / "Заказчики.json"

UPSERT = """
INSERT INTO business_partners
    (source_ref, partner_name, tax_no, address_text, phone_text, partner_type)
VALUES (?, ?, ?, ?, ?, ?)
ON CONFLICT(source_ref) DO UPDATE SET
    partner_name = excluded.partner_name,
    tax_no       = excluded.tax_no,
    address_text = excluded.address_text,
    phone_text   = excluded.phone_text,
    partner_type = excluded.partner_type
"""


def _blank_to_none(value):
    text = (value or "").strip() if isinstance(value, str) else value
    return text or None


def load_partners_from_json(db_file=DB_FILE, json_file=CUSTOMERS_JSON):
    """Импортирует JSON и возвращает, сколько строк пришло из файла."""
    with open(json_file, encoding="utf-8") as fh:
        records = json.load(fh)

    conn = sqlite3.connect(db_file)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        for rec in records:
            conn.execute(UPSERT, (
                rec.get("id"),
                _blank_to_none(rec.get("name")),
                _blank_to_none(rec.get("inn")),
                _blank_to_none(rec.get("addres")),
                _blank_to_none(rec.get("phone")),
                rec.get("type") or "Покупатель",
            ))
        conn.commit()
        imported = conn.execute(
            "SELECT COUNT(*) FROM business_partners WHERE source_ref LIKE '000%'"
        ).fetchone()[0]
    finally:
        conn.close()

    print(f"Из «Заказчики.json» перенесено записей: {imported}")
    return imported


if __name__ == "__main__":
    load_partners_from_json()
