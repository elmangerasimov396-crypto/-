# Задание 2. Разработка базы данных на основании ER-диаграммы

---

__СУБД:__ SQLite 3. __Файл БД:__ `kim_09_02_07.db`.

---

## Состав

* `create_db.sql` — создание таблиц, ограничений и заполнение справочников
  по документам заказчика.
* `import_json.py` — импорт контрагентов из `Заказчики.json`.
* `build_db.py` — сборка БД: схема + импорт JSON.
* `kim_09_02_07.db` — готовая база.
* `check.sql` — контрольные запросы.

---

## Сборка

```bash
python build_db.py
```

Скрипт создаёт БД заново, выполняет `create_db.sql` и импортирует 6 записей
из `Заказчики.json`.

---

## Наполнение

| Таблица | Записей |
|---|---:|
| `units` | 3 |
| `items` | 9 |
| `counterparties` | 8 (6 из JSON + исполнитель и заказчик из заказа покупателя) |
| `prices` | 8 |
| `product_specifications` | 8 |
| `customer_orders` | 1 |
| `customer_order_items` | 1 |
| `production_orders` | 1 |
| `production_order_materials` | 5 |
| `production_order_operations` | 3 |

---

## Импорт JSON

`Заказчики.json` содержит 6 записей с полями `id`, `name`, `inn`, `addres`,
`phone`, `type`. Скрипт `import_json.py` переносит их в таблицу
`counterparties`:

* `id` → `external_id`;
* `name` → `name`;
* `inn` → `inn`;
* `addres` → `address`;
* `phone` → `phone`;
* `type` → `type`.

Повторный запуск не создаёт дублей: используется `ON CONFLICT(external_id)`.

---

## Ограничения целостности

* Первичные ключи `id` во всех таблицах.
* Внешние ключи с `REFERENCES` (включая каскадное удаление позиций заказа).
* `NOT NULL`, `UNIQUE`, `CHECK` для типов, ролей, количеств, цен и статусов.
* `PRAGMA foreign_keys = ON` включается при сборке.
