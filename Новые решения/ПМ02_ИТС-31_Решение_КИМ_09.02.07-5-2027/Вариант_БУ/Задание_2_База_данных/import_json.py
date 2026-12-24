# -*- coding: utf-8 -*-
"""Импорт справочника заказчиков из Заказчики.json в таблицу counterparties."""

import json
import os
import sqlite3
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "kim_09_02_07.db")
JSON_PATH = os.path.join(BASE, "..", "Исходные_данные", "Заказчики.json")


def import_customers(db_path=DB, json_path=JSON_PATH):
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    sql = """
        INSERT INTO counterparties (external_id, name, inn, address, phone, type)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(external_id) DO UPDATE SET
            name = excluded.name,
            inn = excluded.inn,
            address = excluded.address,
            phone = excluded.phone,
            type = excluded.type
    """
    for row in data:
        con.execute(
            sql,
            (
                row.get("id"),
                row.get("name", "").strip(),
                row.get("inn") or None,
                row.get("addres") or None,
                row.get("phone") or None,
                row.get("type", "Покупатель"),
            ),
        )
    con.commit()
    count = con.execute(
        'SELECT COUNT(*) FROM counterparties WHERE external_id LIKE "000%"'
    ).fetchone()[0]
    con.close()
    print("Импортировано записей из JSON:", count)
    return count


if __name__ == "__main__":
    import_customers()
