"""
Lightweight Streamlit dashboard on top of the MARTS schema.

Run with:
    streamlit run dashboard/app.py
"""
import os

import pandas as pd
import snowflake.connector
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Stock Pipeline Dashboard", layout="wide")


@st.cache_resource
def get_connection():
    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        role=os.getenv("SNOWFLAKE_ROLE", "TRANSFORM_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "ETL_WH"),
        database=os.getenv("SNOWFLAKE_DATABASE", "STOCK_PIPELINE"),
        schema="MARTS",
    )


@st.cache_data(ttl=3600)
def load_prices(symbol: str) -> pd.DataFrame:
    conn = get_connection()
    query = """
        SELECT p.trade_date, p.close_price, p.daily_return, p.volume,
               m.moving_avg_7d, m.moving_avg_20d, m.stddev_20d
        FROM fct_stock_prices p
        JOIN fct_moving_averages m
          ON p.symbol = m.symbol AND p.trade_date = m.trade_date
        WHERE p.symbol = %s
        ORDER BY p.trade_date
    """
    return pd.read_sql(query, conn, params=(symbol,))


st.title("📈 Stock Pipeline Dashboard")
st.caption("Data sourced from Alpha Vantage → Snowflake → dbt marts")

symbol = st.selectbox("Symbol", ["AAPL", "MSFT", "GOOGL", "AMZN"])

df = load_prices(symbol)

if df.empty:
    st.warning("No data found. Make sure the pipeline has run at least once for this symbol.")
else:
    col1, col2, col3 = st.columns(3)
    latest = df.iloc[-1]
    col1.metric("Latest close", f"${latest['CLOSE_PRICE']:.2f}")
    col2.metric("Daily return", f"{latest['DAILY_RETURN']*100:.2f}%" if pd.notna(latest["DAILY_RETURN"]) else "n/a")
    col3.metric("20d volatility", f"{latest['STDDEV_20D']:.2f}" if pd.notna(latest["STDDEV_20D"]) else "n/a")

    st.subheader("Price & moving averages")
    chart_df = df.set_index("TRADE_DATE")[["CLOSE_PRICE", "MOVING_AVG_7D", "MOVING_AVG_20D"]]
    st.line_chart(chart_df)

    st.subheader("Volume")
    st.bar_chart(df.set_index("TRADE_DATE")["VOLUME"])

    st.subheader("Raw data")
    st.dataframe(df, use_container_width=True)
