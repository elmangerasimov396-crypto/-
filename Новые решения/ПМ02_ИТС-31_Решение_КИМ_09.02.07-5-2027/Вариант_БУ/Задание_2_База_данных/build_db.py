# -*- coding: utf-8 -*-
"""Сборка учебной БД: схема + справочники + импорт JSON."""

import os
import sqlite3
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "kim_09_02_07.db")
SQL = os.path.join(BASE, "create_db.sql")

sys.path.insert(0, BASE)
from import_json import import_customers  # noqa: E402

if os.path.exists(DB):
    os.remove(DB)

con = sqlite3.connect(DB)
con.executescript(open(SQL, encoding="utf-8").read())
con.commit()
con.close()

import_customers()

con = sqlite3.connect(DB)
print("\nПроверка наполнения:")
for t in [
    "units",
    "items",
    "counterparties",
    "prices",
    "product_specifications",
    "customer_orders",
    "customer_order_items",
    "production_orders",
    "production_order_materials",
    "production_order_operations",
]:
    n = con.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
    print("  %-28s %d" % (t, n))
print("\nЗаказчики:")
for row in con.execute("SELECT external_id, name, type FROM counterparties ORDER BY id"):
    print("  ", row)
con.close()
print("\nБД создана:", DB)
