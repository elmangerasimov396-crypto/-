# -*- coding: utf-8 -*-
"""Запуск запроса задания 3 и выгрузка его результата в result.csv.

Читает SQL из query_order_cost.sql, выполняет его по базе задания 2 и
сохраняет строки с разделителем «;» в кодировке UTF-8 с BOM, чтобы файл
корректно открывался в Excel с русскими названиями.
"""
import csv
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_FILE = HERE.parent / "Задание_2_База_данных" / "kim_09_02_07.db"
QUERY_FILE = HERE / "query_order_cost.sql"
CSV_FILE = HERE / "result.csv"


def main():
    query_text = QUERY_FILE.read_text(encoding="utf-8")
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(query_text)
        rows = cursor.fetchall()
        columns = [d[0] for d in cursor.description]
    finally:
        conn.close()

    print(" | ".join(columns))
    for row in rows:
        print(" | ".join(str(row[col]) for col in columns))

    with open(CSV_FILE, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row[col] for col in columns])

    print(f"\nСтрок в результате: {len(rows)}; файл: {CSV_FILE}")


if __name__ == "__main__":
    main()
