-- ---------------------------------------------------------------------
-- КИМ 09.02.07-5-2027, вариант БУ, задание 2
-- Создание базы данных на основании ER-диаграммы (SQLite 3)
-- ---------------------------------------------------------------------
pragma foreign_keys = on;

drop table if exists production_order_operations;
drop table if exists production_order_materials;
drop table if exists production_orders;
drop table if exists customer_order_items;
drop table if exists customer_orders;
drop table if exists prices;
drop table if exists product_specifications;
drop table if exists counterparties;
drop table if exists items;
drop table if exists units;

-- Справочник единиц измерения
create table units (
  id          integer primary key autoincrement,
  name        text not null unique
);

-- Номенклатура: продукция, материалы, технологические операции
create table items (
  id              integer primary key autoincrement,
  code            text not null unique,
  name            text not null,
  item_type       text not null check (item_type in ('product', 'material', 'operation', 'service')),
  unit_id         integer not null references units(id),
  production_code text unique
);

-- Контрагенты (поставщики, покупатели, исполнители)
create table counterparties (
  id          integer primary key autoincrement,
  external_id text unique,
  name        text not null,
  inn         text,
  address     text,
  phone       text,
  type        text not null check (type in ('Поставщик', 'Покупатель', 'Исполнитель'))
);

-- Спецификация продукции: нормы расхода материалов и нормы времени операций
create table product_specifications (
  id           integer primary key autoincrement,
  product_id   integer not null references items(id),
  line_type    text not null check (line_type in ('material', 'operation')),
  component_id integer not null references items(id),
  quantity     real not null check (quantity > 0),
  unit_id      integer not null references units(id),
  norm_time    real,
  unique (product_id, line_type, component_id)
);

-- Цены номенклатуры
create table prices (
  id         integer primary key autoincrement,
  item_id    integer not null references items(id),
  price      real not null check (price >= 0),
  currency   text not null default 'RUB',
  valid_from text not null default '2026-01-01',
  unique (item_id, valid_from)
);

-- Заказ покупателя
create table customer_orders (
  id           integer primary key autoincrement,
  number       text not null,
  order_date   text not null,
  executor_id  integer references counterparties(id),
  customer_id  integer not null references counterparties(id),
  total_amount real not null default 0 check (total_amount >= 0)
);

-- Позиции заказа покупателя
create table customer_order_items (
  id       integer primary key autoincrement,
  order_id integer not null references customer_orders(id) on delete cascade,
  item_id  integer not null references items(id),
  quantity real not null check (quantity > 0),
  price    real not null check (price >= 0),
  discount real not null default 0 check (discount >= 0),
  amount   real not null check (amount >= 0)
);

-- Заказ на производство
create table production_orders (
  id          integer primary key autoincrement,
  number      text not null,
  launch_date text not null,
  division    text,
  product_id  integer not null references items(id),
  quantity    real not null check (quantity > 0),
  unit_id     integer not null references units(id)
);

-- Потребность заказа на производство в материалах
create table production_order_materials (
  id                  integer primary key autoincrement,
  production_order_id integer not null references production_orders(id) on delete cascade,
  item_id             integer not null references items(id),
  quantity            real not null check (quantity > 0),
  unit_id             integer not null references units(id)
);

-- Технологические операции заказа на производство
create table production_order_operations (
  id                  integer primary key autoincrement,
  production_order_id integer not null references production_orders(id) on delete cascade,
  operation_id        integer not null references items(id),
  quantity            real not null check (quantity > 0),
  unit_id             integer not null references units(id)
);

-- ---------------------------------------------------------------------
-- Начальное заполнение справочников (по документам заказчика)
-- ---------------------------------------------------------------------
insert into units (id, name) values
  (1, 'шт'),
  (2, 'тыс. шт'),
  (3, 'ч');

insert into items (id, code, name, item_type, unit_id, production_code) values
  (1, 'ФР-00000034', 'Стол кухонный "Самобранка"', 'product', 1, 'НФ-00000006'),
  (2, 'ФР-00000009', 'Столешница круглая', 'material', 1, null),
  (3, 'ФР-00000013', 'Мебельная деталь 500х800', 'material', 1, null),
  (4, 'ФР-00000016', 'Мебельная деталь 600х800', 'material', 1, null),
  (5, 'ФР-00000027', 'Евровинт 6,5х5', 'material', 2, null),
  (6, 'ФР-00000026', 'Опора', 'material', 1, null),
  (7, 'ФР-00000053', 'Сборка модулей', 'operation', 3, null),
  (8, 'ФР-00000052', 'Распил ДСП, МДФ и листового материала', 'operation', 3, null),
  (9, 'ФР-00000494', 'Упаковка', 'operation', 1, null);

insert into prices (item_id, price, currency, valid_from) values
  (2, 3250.00, 'RUB', '2026-01-01'),
  (3, 95.00,   'RUB', '2026-01-01'),
  (4, 140.00,  'RUB', '2026-01-01'),
  (5, 595.00,  'RUB', '2026-01-01'),
  (6, 245.00,  'RUB', '2026-01-01'),
  (7, 1400.00, 'RUB', '2026-01-01'),
  (8, 450.00,  'RUB', '2026-01-01'),
  (9, 950.00,  'RUB', '2026-01-01');

-- Спецификация изделия «Стол кухонный "Самобранка"» (на 1 изделие)
insert into product_specifications (product_id, line_type, component_id, quantity, unit_id, norm_time) values
  (1, 'material',  2, 1.000, 1, null),
  (1, 'material',  3, 2.000, 1, null),
  (1, 'material',  4, 4.000, 1, null),
  (1, 'material',  5, 0.012, 2, null),
  (1, 'material',  6, 4.000, 1, null),
  (1, 'operation', 7, 1.000, 3, 0.75),
  (1, 'operation', 8, 1.000, 3, 1.50),
  (1, 'operation', 9, 1.000, 1, 0.50);

-- ---------------------------------------------------------------------
-- Контрагенты из файла Заказчики.json (импорт выполняется import_json.py)
-- Ниже — исполнитель и заказчик из документов «Заказ покупателя.xlsx»
-- ---------------------------------------------------------------------
insert into counterparties (external_id, name, inn, address, phone, type) values
  ('EXEC-1', 'ООО ТД "Вершина"', null, null, null, 'Исполнитель'),
  ('CUST-1', 'ИП Томилин Александр Сергеевич', null, null, null, 'Покупатель');

-- ---------------------------------------------------------------------
-- Заказ покупателя № 1 от 22.04.2026
-- ---------------------------------------------------------------------
insert into customer_orders (id, number, order_date, executor_id, customer_id, total_amount)
select 1, '1', '2026-04-22',
   (select id from counterparties where external_id = 'EXEC-1'),
   (select id from counterparties where external_id = 'CUST-1'),
   26828.00;

insert into customer_order_items (order_id, item_id, quantity, price, discount, amount) values
  (1, 1, 2.0, 14120.00, 1412.00, 26828.00);

-- ---------------------------------------------------------------------
-- Заказ на производство № 1 от 23.04.2026
-- ---------------------------------------------------------------------
insert into production_orders (id, number, launch_date, division, product_id, quantity, unit_id) values
  (1, '1', '2026-04-23', 'Основное подразделение', 1, 2.0, 1);

insert into production_order_materials (production_order_id, item_id, quantity, unit_id) values
  (1, 2, 2.000, 1),
  (1, 3, 4.000, 1),
  (1, 4, 8.000, 1),
  (1, 5, 0.024, 2),
  (1, 6, 8.000, 1);

insert into production_order_operations (production_order_id, operation_id, quantity, unit_id) values
  (1, 7, 2.0, 3),
  (1, 8, 2.0, 3),
  (1, 9, 2.0, 1);
