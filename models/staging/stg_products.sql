-- Product catalogue.
select
    product_id,
    product_name,
    category,
    price_aed
from {{ ref('raw_products') }}
