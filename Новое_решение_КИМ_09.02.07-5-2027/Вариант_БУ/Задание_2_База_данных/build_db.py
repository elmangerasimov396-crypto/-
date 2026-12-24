# -*- coding: utf-8 -*-
"""Пересоздание kim_09_02_07.db с нуля: схема, справочники, импорт JSON.

Старый файл базы удаляется, поэтому запуск всегда даёт одинаковую
структуру и наполнение (кроме служебного порядка строк после импорта).
"""
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_FILE = HERE / "kim_09_02_07.db"
SCHEMA_FILE = HERE / "create_db.sql"

sys.path.insert(0, str(HERE))
from import_json import load_partners_from_json  # noqa: E402

TABLES = [
    "meas_units", "nomenclature", "business_partners", "item_prices",
    "product_composition", "buyer_orders", "buyer_order_lines",
    "work_orders", "work_order_materials", "work_order_operations",
]


def rebuild():
    if DB_FILE.exists():
        DB_FILE.unlink()

    conn = sqlite3.connect(DB_FILE)
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    conn.commit()
    conn.close()

    load_partners_from_json()

    conn = sqlite3.connect(DB_FILE)
    print("\nИтоговое наполнение таблиц:")
    for table in TABLES:
        rows = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:<26} {rows}")
    print("\nКонтрагенты в базе:")
    for ref, name, kind in conn.execute(
            "SELECT source_ref, partner_name, partner_type "
            "FROM business_partners ORDER BY partner_id"):
        print(f"  [{ref}] {name} — {kind}")
    conn.close()
    print(f"\nГотово: {DB_FILE}")


if __name__ == "__main__":
    rebuild()
