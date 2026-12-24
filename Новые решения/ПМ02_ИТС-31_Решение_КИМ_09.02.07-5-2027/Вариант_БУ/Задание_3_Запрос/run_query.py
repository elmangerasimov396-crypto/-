# -*- coding: utf-8 -*-
"""Выполнение SQL-запроса к БД и выгрузка результата в CSV."""

import csv
import os
import sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "..", "Задание_2_База_данных", "kim_09_02_07.db")
SQL = os.path.join(BASE, "query_order_cost.sql")
CSV_OUT = os.path.join(BASE, "result.csv")

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
cur = con.execute(open(SQL, encoding="utf-8").read())
rows = cur.fetchall()
cols = [d[0] for d in cur.description]
print(" | ".join(cols))
for r in rows:
    print(" | ".join(str(r[c]) for c in cols))
with open(CSV_OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(cols)
    for r in rows:
        w.writerow([r[c] for c in cols])
con.close()
print("\nCSV сохранён:", CSV_OUT)
