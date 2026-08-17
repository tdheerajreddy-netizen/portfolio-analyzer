import streamlit as st

from utils.portfolio_math import xirr


def _money(value: float) -> str:
    return f"${value:,.2f}"


def render(metrics: dict) -> None:
    st.subheader("Lifetime performance")
    irr = xirr(metrics["cashflows"])
    cards = st.columns(5)
    cards[0].metric("Total Investment", _money(metrics["total_investment"]))
    cards[1].metric("Total Sells", _money(metrics["total_sells"]))
    cards[2].metric("Current Portfolio Value", _money(metrics["current_value"]))
    cards[3].metric("Total Return", _money(metrics["total_return"]))
    cards[4].metric("XIRR", f"{irr * 100:.2f}%" if irr is not None else "N/A")
    st.caption("Total return includes lifetime sale proceeds plus current holdings value, less purchases and fees. XIRR is money-weighted and treats current value as a final cash flow.")
