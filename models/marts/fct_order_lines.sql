-- One row per product in an order, enriched with the product catalogue.
select
    e.order_id,
    e.order_id || '-' || e.product_id as order_line_id,
    e.user_id,
    e.event_date as order_date,
    e.city,
    e.product_id,
    p.product_name,
    p.category,
    e.quantity,
    e.unit_price,
    e.revenue as revenue_aed
from {{ ref('stg_events') }} as e
left join {{ ref('stg_products') }} as p
    on e.product_id = p.product_id
where e.event_type = 'Order Completed'
