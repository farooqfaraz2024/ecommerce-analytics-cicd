-- Daily e-commerce funnel: unique users reaching each step, plus conversion.
with daily as (
    select
        event_date,
        count(distinct case when event_type = 'Session Started' then user_id end) as visitors,
        count(distinct case when event_type = 'Product Viewed' then user_id end) as product_viewers,
        count(distinct case when event_type = 'Product Added' then user_id end) as cart_adders,
        count(distinct case when event_type = 'Checkout Started' then user_id end) as checkout_starters,
        count(distinct case when event_type = 'Order Completed' then user_id end) as purchasers,
        count(distinct case when event_type = 'Order Completed' then order_id end) as orders,
        coalesce(sum(case when event_type = 'Order Completed' then revenue end), 0) as revenue_aed
    from {{ ref('stg_events') }}
    group by event_date
)

select
    event_date,
    visitors,
    product_viewers,
    cart_adders,
    checkout_starters,
    purchasers,
    orders,
    round(revenue_aed, 2) as revenue_aed,
    round(purchasers / nullif(visitors, 0), 4) as visitor_conversion_rate,
    round(purchasers / nullif(checkout_starters, 0), 4) as checkout_conversion_rate
from daily
