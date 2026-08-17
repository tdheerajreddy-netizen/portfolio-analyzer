import pandas as pd
import plotly.express as px
import streamlit as st

from utils.llm_agent import groq_available, health_summary


def _money(value: float) -> str:
    return f"${value:,.2f}"


def render(holdings: pd.DataFrame, metrics: dict, context: str) -> None:
    st.subheader("Current allocation")
    if holdings.empty:
        st.info("No open holdings were found in the uploaded history.")
        return
    chart_data = holdings.dropna(subset=["Current Value"])
    if not chart_data.empty:
        fig = px.pie(chart_data, names="Ticker Symbol", values="Current Value", hole=0.42)
        fig.update_layout(margin=dict(l=0, r=0, t=25, b=0), legend_title_text="Ticker")
        st.plotly_chart(fig, use_container_width=True)
    st.metric("Total Current Portfolio Value", _money(metrics["current_value"]))
    display = holdings.drop(columns=["Open Cost Basis"], errors="ignore").copy()
    st.dataframe(
        display,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Avg Cost Basis": st.column_config.NumberColumn(format="$%.2f"),
            "Current Price": st.column_config.NumberColumn(format="$%.2f"),
            "Current Value": st.column_config.NumberColumn(format="$%.2f"),
            "Unrealized Profit/Gain": st.column_config.NumberColumn(format="$%.2f"),
            "Unrealized %": st.column_config.NumberColumn(format="%.2f%%"),
            "Current Quantity": st.column_config.NumberColumn(format="%.4f"),
        },
    )
    st.subheader("AI portfolio pulse")
    if groq_available():
        try:
            st.info(health_summary(context), icon="🤖")
        except Exception as exc:
            st.warning(f"Groq analysis is unavailable: {exc}")
    else:
        st.info("Add `GROQ_API_KEY` to `.env` to enable the AI portfolio pulse.")
