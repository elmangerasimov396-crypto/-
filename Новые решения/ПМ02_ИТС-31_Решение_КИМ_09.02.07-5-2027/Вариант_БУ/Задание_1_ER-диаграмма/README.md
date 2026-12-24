# Задание 1. Проектирование ER-диаграммы

---

__Результат:__ `ER-диаграмма.pdf` — одна страница A3, альбомная ориентация.

---

## Сущности (10)

| Сущность | Назначение |
|---|---|
| `units` | Справочник единиц измерения (шт, тыс. шт, ч) |
| `items` | Номенклатура: продукция, материалы, технологические операции |
| `counterparties` | Контрагенты: поставщики, покупатели, исполнители |
| `prices` | Цены номенклатуры |
| `product_specifications` | Спецификация продукции: нормы расхода материалов и нормы времени операций |
| `customer_orders` | Заказы покупателей |
| `customer_order_items` | Позиции заказов покупателей |
| `production_orders` | Заказы на производство |
| `production_order_materials` | Потребность заказа на производство в материалах |
| `production_order_operations` | Технологические операции заказа на производство |

---

## Связи

* `units 1 → N items`, `prices`, `product_specifications`, `production_orders`,
  `production_order_materials`, `production_order_operations` — по `unit_id`.
* `items 1 → N prices`, `product_specifications` (как продукция и как компонент),
  `customer_order_items`, `production_orders`, `production_order_materials`,
  `production_order_operations`.
* `counterparties 1 → N customer_orders` — заказчик и исполнитель.
* `customer_orders 1 → N customer_order_items`.
* `production_orders 1 → N production_order_materials`,
  `production_order_operations`.

---

## Соответствие 3НФ

* Все атрибуты атомарны, повторяющиеся группы вынесены в отдельные таблицы
  (позиции заказа, потребности в материалах, операции, спецификация, цены).
* Неключевые атрибуты зависят только от первичного ключа своей таблицы;
  транзитивных зависимостей нет: названия единиц, контрагентов и номенклатуры
  хранятся в справочниках и связаны внешними ключами.
* Ссылочная целостность обеспечивается внешними ключами (`FK`) и ограничениями
  `NOT NULL`, `UNIQUE`, `CHECK`.
* «Расчёт стоимости» — производная отчётная форма, поэтому отдельной сущностью
  не выделяется: она строится по `product_specifications`, `prices` и позициям
  заказа (см. задание 3).

---

## Исходники

* `ER-диаграмма.html` — векторный исходник (SVG внутри HTML).
* `make_er.py` — генератор HTML/SVG.
* `ER-диаграмма.pdf` — итоговый PDF для сдачи.
