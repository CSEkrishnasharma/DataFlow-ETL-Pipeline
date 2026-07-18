-- Flattens the raw VARIANT payload into typed columns, and dedupes on
-- (symbol, trade_date) in case the extractor's watermark logic ever
-- overlaps with a prior run (e.g. after a manual full-refresh).

with source as (
    select * from {{ source('raw', 'stock_prices_raw') }}
),

flattened as (
    select
        raw_data:symbol::string        as symbol,
        raw_data:trade_date::date      as trade_date,
        raw_data:open::float           as open_price,
        raw_data:high::float           as high_price,
        raw_data:low::float            as low_price,
        raw_data:close::float          as close_price,
        raw_data:volume::number        as volume,
        raw_data:_extracted_at::timestamp_ntz as extracted_at,
        _loaded_at
    from source
),

deduped as (
    select
        *,
        row_number() over (
            partition by symbol, trade_date
            order by extracted_at desc
        ) as _row_num
    from flattened
)

select
    symbol,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume,
    extracted_at,
    _loaded_at
from deduped
where _row_num = 1
