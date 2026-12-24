-- ---------------------------------------------------------------------
-- КИМ 09.02.07-5-2027, вариант БУ, задание 3
-- Расчёт полной стоимости заказа покупателя с учётом:
--   - количества продукции в заказе;
--   - стоимости материалов по нормам расхода (спецификация);
--   - стоимости технологических операций по нормам времени.
-- СУБД: SQLite 3. Цены — из файла «Цены.xlsx», нормы — из «Спецификация.xlsx».
-- ------------------------------------------------------------=========
with material_cost as (
  select ps.product_id,
     sum(ps.quantity * p.price) as materials_cost
  from product_specifications ps
  join prices p on p.item_id = ps.component_id
  where ps.line_type = 'material'
  group by ps.product_id
),
operation_cost as (
  select ps.product_id,
     sum(ps.norm_time * p.price) as operations_cost
  from product_specifications ps
  join prices p on p.item_id = ps.component_id
  where ps.line_type = 'operation'
  group by ps.product_id
)
select
  co.number                                   as order_number,
  co.order_date                               as order_date,
  customer.name                               as customer,
  product.name                                as product,
  coi.quantity                                as product_qty,
  round(coalesce(mc.materials_cost, 0), 2)    as materials_per_unit,
  round(coalesce(oc.operations_cost, 0), 2)   as operations_per_unit,
  round(coi.quantity * coalesce(mc.materials_cost, 0), 2)   as materials_total,
  round(coi.quantity * coalesce(oc.operations_cost, 0), 2)  as operations_total,
  round(coi.quantity * (coalesce(mc.materials_cost, 0) + coalesce(oc.operations_cost, 0)), 2) as production_cost,
  round(coi.amount, 2)                        as order_amount,
  round(coi.amount - coi.quantity * (coalesce(mc.materials_cost, 0) + coalesce(oc.operations_cost, 0)), 2) as margin
from customer_orders co
join customer_order_items coi on coi.order_id = co.id
join items product on product.id = coi.item_id
join counterparties customer on customer.id = co.customer_id
left join material_cost mc on mc.product_id = product.id
left join operation_cost oc on oc.product_id = product.id
order by co.order_date, co.number;
