-- Fails if an order happened in a session without a "Checkout Started" event,
-- which would mean the checkout event is not firing.
with checkout_sessions as (
    select distinct session_id
    from {{ ref('stg_events') }}
    where event_type = 'Checkout Started'
)

select distinct e.order_id
from {{ ref('stg_events') }} as e
left join checkout_sessions as c
    on e.session_id = c.session_id
where
    e.event_type = 'Order Completed'
    and c.session_id is null
