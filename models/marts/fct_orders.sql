-- One row per order: who ordered, when, where and for how much.
with order_lines as (
    select *
    from {{ ref('stg_events') }}
    where event_type = 'Order Completed'
)

select
    order_id,
    min(user_id) as user_id,
    min(event_time) as ordered_at,
    min(event_date) as order_date,
    min(city) as city,
    min(platform) as platform,
    count(*) as line_count,
    sum(quantity) as item_count,
    round(sum(revenue), 2) as revenue_aed
from order_lines
group by order_id
