-- =====================================================================
-- Задание 3 (КИМ 09.02.07-5-2027, вариант БУ)
-- Полная производственная стоимость заказа покупателя.
--
-- Идея расчёта одним проходом по составу изделия (product_composition):
--   * строки с line_kind = 'material' дают стоимость материалов одного
--     изделия: норма расхода norm_qty умножается на цену компонента;
--   * строки с line_kind = 'operation' дают стоимость операций одного
--     изделия: норма времени time_norm умножается на её цену;
--   * оба итога по изделию потом умножаются на количество из заказа.
-- Разделение материалов и операций выполняет SUM(CASE ...), поэтому
-- отдельная группировка по каждому виду здесь не нужна.
-- СУБД: SQLite 3. Нормы и цены уже лежат в базе задания 2.
-- =====================================================================
WITH unit_cost AS (
    SELECT c.finished_item_id AS item_ref,
           SUM(CASE WHEN c.line_kind = 'material'
                    THEN c.norm_qty * p.unit_price ELSE 0 END) AS mat_one,
           SUM(CASE WHEN c.line_kind = 'operation'
                    THEN c.time_norm * p.unit_price ELSE 0 END) AS ops_one
    FROM product_composition c
    JOIN item_prices p ON p.priced_item_id = c.component_item_id
    GROUP BY c.finished_item_id
)
SELECT o.order_no                                        AS order_number,
       o.placed_on                                       AS order_date,
       buyer.partner_name                                AS customer,
       goods.item_name                                   AS product,
       l.ordered_qty                                     AS product_qty,
       ROUND(COALESCE(u.mat_one, 0), 2)                  AS materials_per_unit,
       ROUND(COALESCE(u.ops_one, 0), 2)                  AS operations_per_unit,
       ROUND(l.ordered_qty * COALESCE(u.mat_one, 0), 2)  AS materials_total,
       ROUND(l.ordered_qty * COALESCE(u.ops_one, 0), 2)  AS operations_total,
       ROUND(l.ordered_qty * (COALESCE(u.mat_one, 0)
                              + COALESCE(u.ops_one, 0)), 2) AS production_cost,
       ROUND(l.line_total, 2)                            AS order_amount,
       ROUND(l.line_total - l.ordered_qty * (COALESCE(u.mat_one, 0)
                              + COALESCE(u.ops_one, 0)), 2) AS margin
FROM buyer_orders o
JOIN buyer_order_lines l ON l.buyer_order_id = o.order_id
JOIN nomenclature goods ON goods.item_id = l.ordered_item_id
JOIN business_partners buyer ON buyer.partner_id = o.buyer_partner_id
LEFT JOIN unit_cost u ON u.item_ref = goods.item_id
ORDER BY o.placed_on, o.order_no;
