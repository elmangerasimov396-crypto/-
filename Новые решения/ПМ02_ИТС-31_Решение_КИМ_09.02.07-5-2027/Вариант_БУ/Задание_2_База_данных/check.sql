-- Контрольные запросы к БД задания 2
select 'units'  as table_name, count(*) as rows_count from units
union all select 'items', count(*) from items
union all select 'counterparties', count(*) from counterparties
union all select 'prices', count(*) from prices
union all select 'product_specifications', count(*) from product_specifications
union all select 'customer_orders', count(*) from customer_orders
union all select 'customer_order_items', count(*) from customer_order_items
union all select 'production_orders', count(*) from production_orders
union all select 'production_order_materials', count(*) from production_order_materials
union all select 'production_order_operations', count(*) from production_order_operations;

-- Контрагенты, импортированные из JSON
select external_id, name, inn, address, phone, type
from counterparties
where external_id like '000%'
order by external_id;

-- Спецификация изделия
select ps.line_type, i.name as component, ps.quantity, u.name as unit, ps.norm_time, p.price
from product_specifications ps
join items i on i.id = ps.component_id
join units u on u.id = ps.unit_id
join prices p on p.item_id = ps.component_id
order by ps.line_type, ps.id;
