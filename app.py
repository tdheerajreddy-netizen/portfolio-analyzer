from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from components import ai_analyst, data_upload, historical_performance, portfolio_view
from utils.data_processing import load_transactions
from utils.llm_agent import portfolio_context
from utils.portfolio_math import build_portfolio, get_live_prices

load_dotenv()

st.set_page_config(page_title="Stock Analyst Agent", page_icon="📈", layout="wide")
st.title("📈 Personal Stock Analyst Agent")
st.caption("US portfolio tracking with live Yahoo Finance data and Groq AI analysis.")

with st.sidebar:
    st.header("CSV format")
    st.markdown("Required: Date, Ticker, Type (BUY/SELL), Quantity, and Price. Common header variants are supported.")
    st.caption("Prices refresh every 5 minutes while the app is open.")

tabs = st.tabs(["Data Upload", "Consolidated Portfolio View", "Historical Performance", "AI Analyst"])

with tabs[0]:
    data_upload.render()

display_df = st.session_state.get("display_transactions")
transactions = st.session_state.get("transactions")
if st.session_state.get("uploaded_file"):
    try:
        display_df, transactions, _ = load_transactions(BytesIO(st.session_state["uploaded_file"]))
        st.session_state["display_transactions"] = display_df
        st.session_state["transactions"] = transactions
    except ValueError as exc:
        st.session_state.pop("transactions", None)
        with tabs[0]:
            st.error(str(exc))

if transactions is not None:
    tickers = tuple(sorted(transactions["ticker"].unique()))
    with st.spinner("Fetching latest market prices..."):
        prices = get_live_prices(tickers)
    holdings, metrics = build_portfolio(transactions, prices)
    holdings_records = holdings.drop(columns=["Open Cost Basis"], errors="ignore").round(4).to_dict("records")
    metric_context = {key: value for key, value in metrics.items() if key != "cashflows"}
    history_records = transactions.assign(date=transactions["date"].dt.strftime("%Y-%m-%d")).to_dict("records")
    context = portfolio_context(holdings_records, metric_context, history_records)
    with tabs[1]:
        portfolio_view.render(holdings, metrics, context)
    with tabs[2]:
        historical_performance.render(metrics)
    with tabs[3]:
        ai_analyst.render(context)
else:
    for tab in tabs[1:]:
        with tab:
            st.info("Upload a valid transaction CSV in the Data Upload tab to view analysis.")
