-- Computes day-over-day return and gap (open vs. prior close) per symbol.
-- Kept as its own layer so marts can stay simple selects/joins rather than
-- re-deriving window functions in multiple downstream models.

with staged as (
    select * from {{ ref('stg_stock_prices') }}
),

with_prior_close as (
    select
        *,
        lag(close_price) over (
            partition by symbol order by trade_date
        ) as prior_close_price
    from staged
)

select
    symbol,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume,
    prior_close_price,
    case
        when prior_close_price is not null and prior_close_price != 0
            then (close_price - prior_close_price) / prior_close_price
        else null
    end as daily_return,
    case
        when prior_close_price is not null
            then open_price - prior_close_price
        else null
    end as overnight_gap
from with_prior_close
