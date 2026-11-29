-- One row per tracked event, with clean types and an event date.
select
    event_id,
    event_time,
    cast(event_time as date) as event_date,
    user_id,
    device_id,
    session_id,
    event_type,
    platform,
    city,
    product_id,
    quantity,
    unit_price,
    order_id,
    revenue
from {{ ref('raw_events') }}
