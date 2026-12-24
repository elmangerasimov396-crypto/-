-- =====================================================================
-- Задание 2 (КИМ 09.02.07-5-2027, вариант БУ) — контрольные запросы
-- =====================================================================
-- Проверочные выборки по базе задания 2 (новые имена таблиц и полей).

-- 1. Сколько строк в каждой таблице схемы.
SELECT tbl.name_table AS table_name, tbl.rows_count
FROM (
    SELECT 'meas_units'           AS name_table, COUNT(*) AS rows_count FROM meas_units
    UNION ALL SELECT 'nomenclature',         COUNT(*) FROM nomenclature
    UNION ALL SELECT 'business_partners',    COUNT(*) FROM business_partners
    UNION ALL SELECT 'item_prices',          COUNT(*) FROM item_prices
    UNION ALL SELECT 'product_composition',  COUNT(*) FROM product_composition
    UNION ALL SELECT 'buyer_orders',         COUNT(*) FROM buyer_orders
    UNION ALL SELECT 'buyer_order_lines',    COUNT(*) FROM buyer_order_lines
    UNION ALL SELECT 'work_orders',          COUNT(*) FROM work_orders
    UNION ALL SELECT 'work_order_materials', COUNT(*) FROM work_order_materials
    UNION ALL SELECT 'work_order_operations',COUNT(*) FROM work_order_operations
) tbl;

-- 2. Контрагенты, пришедшие именно из «Заказчики.json» (коды вида 000...).
SELECT source_ref, partner_name, tax_no, address_text, phone_text, partner_type
FROM business_partners
WHERE source_ref LIKE '000%'
ORDER BY source_ref;

-- 3. Состав одного изделия вместе с ценами компонентов и операций.
SELECT c.line_kind,
       part.item_name AS component_name,
       c.norm_qty,
       u.unit_name,
       c.time_norm,
       p.unit_price
FROM product_composition c
JOIN nomenclature part ON part.item_id = c.component_item_id
JOIN meas_units u ON u.unit_id = c.norm_unit_id
JOIN item_prices p ON p.priced_item_id = c.component_item_id
ORDER BY c.line_kind, c.line_id;
