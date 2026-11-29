-- Fails if any order line has zero or negative revenue.
select *
from {{ ref('fct_order_lines') }}
where revenue_aed <= 0
