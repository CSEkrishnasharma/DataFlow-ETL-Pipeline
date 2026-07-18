-- Custom singular test: fails (returns rows) if any price is <= 0.
-- Business rule that generic column tests can't express on their own.

select
    symbol,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price
from {{ ref('fct_stock_prices') }}
where open_price <= 0
   or high_price <= 0
   or low_price <= 0
   or close_price <= 0
