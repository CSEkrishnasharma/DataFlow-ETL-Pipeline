-- Rolling moving averages per symbol — a common analytical ask, and a good
-- demonstration of window functions over the clean fact table rather than
-- recomputing from raw data.

with prices as (
    select * from {{ ref('fct_stock_prices') }}
)

select
    symbol,
    trade_date,
    close_price,
    avg(close_price) over (
        partition by symbol order by trade_date
        rows between 6 preceding and current row
    ) as moving_avg_7d,
    avg(close_price) over (
        partition by symbol order by trade_date
        rows between 19 preceding and current row
    ) as moving_avg_20d,
    stddev(close_price) over (
        partition by symbol order by trade_date
        rows between 19 preceding and current row
    ) as stddev_20d
from prices
