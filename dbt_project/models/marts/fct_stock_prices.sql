-- Analytics-ready fact table: one row per symbol/day with prices and returns.
-- This is the primary table BI tools / the Streamlit dashboard query against.

select
    symbol,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume,
    daily_return,
    overnight_gap
from {{ ref('int_daily_returns') }}
