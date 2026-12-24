-- =====================================================================
-- Задание 2 (КИМ 09.02.07-5-2027, вариант БУ)
-- Схема базы данных по ER-диаграмме задания 1, движок SQLite 3.
-- Таблицы созданы в порядке от справочников к документам, чтобы внешние
-- ключи всегда ссылались на уже существующие таблицы.
-- =====================================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS buyer_order_lines;
DROP TABLE IF EXISTS work_order_operations;
DROP TABLE IF EXISTS work_order_materials;
DROP TABLE IF EXISTS work_orders;
DROP TABLE IF EXISTS buyer_orders;
DROP TABLE IF EXISTS product_composition;
DROP TABLE IF EXISTS item_prices;
DROP TABLE IF EXISTS business_partners;
DROP TABLE IF EXISTS nomenclature;
DROP TABLE IF EXISTS meas_units;

-- Справочник единиц измерения (шт, тыс. шт, часы).
CREATE TABLE meas_units (
    unit_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    unit_name TEXT NOT NULL UNIQUE
);

-- Каталог номенклатуры: готовая продукция, материалы, операции и услуга упаковки.
-- prod_code заполнен только для стола (код из заказа на производство).
CREATE TABLE nomenclature (
    item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    item_code    TEXT NOT NULL UNIQUE,
    item_name    TEXT NOT NULL,
    item_kind    TEXT NOT NULL
                 CHECK (item_kind IN ('product', 'material', 'operation', 'service')),
    base_unit_id INTEGER NOT NULL REFERENCES meas_units(unit_id),
    prod_code    TEXT UNIQUE
);

-- Контрагенты предприятия. source_ref хранит внешний код из «Заказчики.json»
-- (строки вида 000000001) либо служебную метку исполнителя/покупателя заказа.
CREATE TABLE business_partners (
    partner_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    source_ref   TEXT UNIQUE,
    partner_name TEXT NOT NULL,
    tax_no       TEXT,
    address_text TEXT,
    phone_text   TEXT,
    partner_type TEXT NOT NULL
                 CHECK (partner_type IN ('Поставщик', 'Покупатель', 'Исполнитель'))
);

-- Прайс по позициям номенклатуры. Цена действует с effective_from;
-- сочетание (позиция, дата) уникально, чтобы не было двух цен на один день.
CREATE TABLE item_prices (
    price_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    priced_item_id INTEGER NOT NULL REFERENCES nomenclature(item_id),
    unit_price     REAL NOT NULL CHECK (unit_price >= 0),
    currency_code  TEXT NOT NULL DEFAULT 'RUB',
    effective_from TEXT NOT NULL DEFAULT '2026-01-01',
    UNIQUE (priced_item_id, effective_from)
);

-- Состав изделия на одну единицу:
--   line_kind = 'material'  -> norm_qty это норма расхода;
--   line_kind = 'operation' -> дополнительно time_norm это норма времени.
CREATE TABLE product_composition (
    line_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    finished_item_id   INTEGER NOT NULL REFERENCES nomenclature(item_id),
    line_kind          TEXT NOT NULL CHECK (line_kind IN ('material', 'operation')),
    component_item_id  INTEGER NOT NULL REFERENCES nomenclature(item_id),
    norm_qty           REAL NOT NULL CHECK (norm_qty > 0),
    norm_unit_id       INTEGER NOT NULL REFERENCES meas_units(unit_id),
    time_norm          REAL,
    UNIQUE (finished_item_id, line_kind, component_item_id)
);

-- Заказ покупателя: у документа есть исполнитель (наше предприятие) и покупатель.
CREATE TABLE buyer_orders (
    order_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    order_no            TEXT NOT NULL,
    placed_on           TEXT NOT NULL,
    executor_partner_id INTEGER REFERENCES business_partners(partner_id),
    buyer_partner_id    INTEGER NOT NULL REFERENCES business_partners(partner_id),
    doc_total           REAL NOT NULL DEFAULT 0 CHECK (doc_total >= 0)
);

-- Строки заказа покупателя (товар, количество, цена со скидкой, итог строки).
CREATE TABLE buyer_order_lines (
    line_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_order_id  INTEGER NOT NULL REFERENCES buyer_orders(order_id) ON DELETE CASCADE,
    ordered_item_id INTEGER NOT NULL REFERENCES nomenclature(item_id),
    ordered_qty     REAL NOT NULL CHECK (ordered_qty > 0),
    sale_price      REAL NOT NULL CHECK (sale_price >= 0),
    discount_amt    REAL NOT NULL DEFAULT 0 CHECK (discount_amt >= 0),
    line_total      REAL NOT NULL CHECK (line_total >= 0)
);

-- Заказ на производство: какое изделие, сколько и в каком подразделении делаем.
CREATE TABLE work_orders (
    work_order_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    work_no                TEXT NOT NULL,
    start_date             TEXT NOT NULL,
    shop_name              TEXT,
    manufactured_item_id   INTEGER NOT NULL REFERENCES nomenclature(item_id),
    planned_qty            REAL NOT NULL CHECK (planned_qty > 0),
    planned_unit_id        INTEGER NOT NULL REFERENCES meas_units(unit_id)
);

-- Рассчитанная потребность производственного заказа в материалах.
CREATE TABLE work_order_materials (
    need_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    work_order_ref INTEGER NOT NULL REFERENCES work_orders(work_order_id) ON DELETE CASCADE,
    material_item_id INTEGER NOT NULL REFERENCES nomenclature(item_id),
    needed_qty     REAL NOT NULL CHECK (needed_qty > 0),
    need_unit_id   INTEGER NOT NULL REFERENCES meas_units(unit_id)
);

-- Операции, назначенные наряду на производство (количество — в часах либо штуках упаковки).
CREATE TABLE work_order_operations (
    op_line_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    work_order_ref   INTEGER NOT NULL REFERENCES work_orders(work_order_id) ON DELETE CASCADE,
    operation_item_id INTEGER NOT NULL REFERENCES nomenclature(item_id),
    op_qty           REAL NOT NULL CHECK (op_qty > 0),
    op_unit_id       INTEGER NOT NULL REFERENCES meas_units(unit_id)
);

-- ---------------------------------------------------------------------
-- Первичное наполнение по файлам заказчика.
-- Цены и нормы перенесены из «Цены.xlsx» и «Спецификация.xlsx».
-- ---------------------------------------------------------------------
INSERT INTO meas_units (unit_id, unit_name) VALUES
    (1, 'шт'),
    (2, 'тыс. шт'),
    (3, 'ч');

INSERT INTO nomenclature (item_id, item_code, item_name, item_kind, base_unit_id, prod_code) VALUES
    (1, 'ФР-00000034', 'Стол кухонный "Самобранка"', 'product', 1, 'НФ-00000006'),
    (2, 'ФР-00000009', 'Столешница круглая', 'material', 1, NULL),
    (3, 'ФР-00000013', 'Мебельная деталь 500х800', 'material', 1, NULL),
    (4, 'ФР-00000016', 'Мебельная деталь 600х800', 'material', 1, NULL),
    (5, 'ФР-00000027', 'Евровинт 6,5х5', 'material', 2, NULL),
    (6, 'ФР-00000026', 'Опора', 'material', 1, NULL),
    (7, 'ФР-00000053', 'Сборка модулей', 'operation', 3, NULL),
    (8, 'ФР-00000052', 'Распил ДСП, МДФ и листового материала', 'operation', 3, NULL),
    (9, 'ФР-00000494', 'Упаковка', 'operation', 1, NULL);

INSERT INTO item_prices (priced_item_id, unit_price, currency_code, effective_from) VALUES
    (2, 3250.00, 'RUB', '2026-01-01'),
    (3,   95.00, 'RUB', '2026-01-01'),
    (4,  140.00, 'RUB', '2026-01-01'),
    (5,  595.00, 'RUB', '2026-01-01'),
    (6,  245.00, 'RUB', '2026-01-01'),
    (7, 1400.00, 'RUB', '2026-01-01'),
    (8,  450.00, 'RUB', '2026-01-01'),
    (9,  950.00, 'RUB', '2026-01-01');

INSERT INTO product_composition
    (finished_item_id, line_kind, component_item_id, norm_qty, norm_unit_id, time_norm) VALUES
    (1, 'material',  2, 1.000, 1, NULL),
    (1, 'material',  3, 2.000, 1, NULL),
    (1, 'material',  4, 4.000, 1, NULL),
    (1, 'material',  5, 0.012, 2, NULL),
    (1, 'material',  6, 4.000, 1, NULL),
    (1, 'operation', 7, 1.000, 3, 0.75),
    (1, 'operation', 8, 1.000, 3, 1.50),
    (1, 'operation', 9, 1.000, 1, 0.50);

-- Исполнитель и покупатель берутся из «Заказ покупателя.xlsx» и не дублируют
-- записи «Заказчики.json» (его импорт добавит ещё шесть контрагентов).
INSERT INTO business_partners (source_ref, partner_name, tax_no, address_text, phone_text, partner_type) VALUES
    ('EXEC-1', 'ООО ТД "Вершина"', NULL, NULL, NULL, 'Исполнитель'),
    ('CUST-1', 'ИП Томилин Александр Сергеевич', NULL, NULL, NULL, 'Покупатель');

-- Заказ покупателя № 1 (22.04.2026): два стола по 14120 руб. со скидкой 1412 руб.
INSERT INTO buyer_orders (order_id, order_no, placed_on, executor_partner_id, buyer_partner_id, doc_total)
SELECT 1, '1', '2026-04-22',
       (SELECT partner_id FROM business_partners WHERE source_ref = 'EXEC-1'),
       (SELECT partner_id FROM business_partners WHERE source_ref = 'CUST-1'),
       26828.00;

INSERT INTO buyer_order_lines
    (buyer_order_id, ordered_item_id, ordered_qty, sale_price, discount_amt, line_total) VALUES
    (1, 1, 2.0, 14120.00, 1412.00, 26828.00);

-- Заказ на производство № 1 (23.04.2026, основное подразделение).
INSERT INTO work_orders
    (work_order_id, work_no, start_date, shop_name, manufactured_item_id, planned_qty, planned_unit_id) VALUES
    (1, '1', '2026-04-23', 'Основное подразделение', 1, 2.0, 1);

INSERT INTO work_order_materials
    (work_order_ref, material_item_id, needed_qty, need_unit_id) VALUES
    (1, 2, 2.000, 1),
    (1, 3, 4.000, 1),
    (1, 4, 8.000, 1),
    (1, 5, 0.024, 2),
    (1, 6, 8.000, 1);

INSERT INTO work_order_operations
    (work_order_ref, operation_item_id, op_qty, op_unit_id) VALUES
    (1, 7, 2.0, 3),
    (1, 8, 2.0, 3),
    (1, 9, 2.0, 1);
