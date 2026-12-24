# Задание 2. Создание базы данных по ER-диаграмме

**СУБД:** SQLite 3. **Хранилище:** `kim_09_02_07.db`.

## Состав папки

* `create_db.sql` — создание таблиц, ограничений и заполнение справочников
  по документам заказчика.
* `import_json.py` — загрузка контрагентов из `Заказчики.json`.
* `build_db.py` — полная сборка БД: схема + импорт JSON.
* `kim_09_02_07.db` — готовая база.
* `check.sql` — контрольные выборки для самопроверки.

## Сборка

```bash
python build_db.py
```

Команда создаёт файл базы заново, прогоняет `create_db.sql` и переносит
6 строк из `Заказчики.json`.

## Что лежит в таблицах

| Таблица | Записей |
|:---:|---:|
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

## Как грузится JSON

В `Заказчики.json` — 6 объектов с ключами `id`, `name`, `inn`, `addres`,
`phone`, `type`. Скрипт `import_json.py` раскладывает их по колонкам таблицы
`counterparties`:

* `id` → `external_id`;
* `name` → `name`;
* `inn` → `inn`;
* `addres` → `address`;
* `phone` → `phone`;
* `type` → `type`.

Повторный запуск дубликатов не плодит: конфликты гасятся через
`ON CONFLICT(external_id)`.

## Ограничения целостности

* Первичные ключи `id` присутствуют во всех таблицах.
* Внешние ключи с `REFERENCES` (включая каскадное удаление позиций заказа).
* `NOT NULL`, `UNIQUE`, `CHECK` покрывают типы, роли, количества, цены
  и статусы.
* `PRAGMA foreign_keys = ON` включается на этапе сборки.
