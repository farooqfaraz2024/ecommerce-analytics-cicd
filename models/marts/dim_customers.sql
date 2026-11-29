-- One row per customer with lifetime metrics.
with activity as (
    select
        user_id,
        min(city) as city,
        min(platform) as first_platform,
        min(event_date) as first_seen_date,
        max(event_date) as last_seen_date,
        count(distinct session_id) as sessions
    from {{ ref('stg_events') }}
    group by user_id
),

orders as (
    select
        user_id,
        count(*) as orders,
        min(order_date) as first_order_date,
        sum(revenue_aed) as lifetime_revenue_aed
    from {{ ref('fct_orders') }}
    group by user_id
)

select
    a.user_id,
    a.city,
    a.first_platform,
    a.first_seen_date,
    a.last_seen_date,
    a.sessions,
    o.first_order_date,
    coalesce(o.orders, 0) as orders,
    round(coalesce(o.lifetime_revenue_aed, 0), 2) as lifetime_revenue_aed,
    coalesce(o.orders, 0) > 0 as is_customer,
    coalesce(o.orders, 0) > 1 as is_repeat_customer
from activity as a
left join orders as o
    on a.user_id = o.user_id
