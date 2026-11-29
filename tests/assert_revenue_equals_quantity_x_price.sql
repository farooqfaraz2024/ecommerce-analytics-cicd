-- Fails if line revenue doesn't equal quantity x unit price (tracking bug check).
select *
from {{ ref('fct_order_lines') }}
where abs(revenue_aed - quantity * unit_price) > 0.01
