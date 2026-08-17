"""FIFO accounting, live market data, and return calculations."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import date

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf


@st.cache_data(ttl=300, show_spinner=False)
def get_live_prices(tickers: tuple[str, ...]) -> dict[str, float]:
    """Get recent regular-market prices, falling back to the latest close."""
    prices: dict[str, float] = {}
    if not tickers:
        return prices
    try:
        downloaded = yf.download(list(tickers), period="5d", progress=False, auto_adjust=False)
        closes = downloaded.get("Close")
        if closes is not None:
            if isinstance(closes, pd.Series):
                closes = closes.to_frame(name=tickers[0])
            for ticker in tickers:
                if ticker in closes.columns:
                    values = closes[ticker].dropna()
                    if not values.empty:
                        prices[ticker] = float(values.iloc[-1])
    except Exception:
        pass
    return prices


def build_portfolio(transactions: pd.DataFrame, prices: dict[str, float]) -> tuple[pd.DataFrame, dict]:
    """Calculate open lots and metrics using FIFO for every sale."""
    lots: dict[str, deque[list[float]]] = defaultdict(deque)
    realized_gain = 0.0
    total_buy_cash = 0.0
    total_sell_proceeds = 0.0
    cashflows: list[tuple[date, float]] = []

    for trade in transactions.itertuples(index=False):
        gross = float(trade.quantity * trade.price)
        if trade.type == "BUY":
            unit_cost = (gross + trade.fees) / trade.quantity
            lots[trade.ticker].append([float(trade.quantity), unit_cost])
            total_buy_cash += gross + trade.fees
            cashflows.append((trade.date.date(), -(gross + trade.fees)))
        else:
            proceeds = gross - trade.fees
            total_sell_proceeds += proceeds
            cashflows.append((trade.date.date(), proceeds))
            remaining = float(trade.quantity)
            cost_sold = 0.0
            while remaining > 1e-9 and lots[trade.ticker]:
                lot_qty, lot_unit_cost = lots[trade.ticker][0]
                used = min(remaining, lot_qty)
                cost_sold += used * lot_unit_cost
                lot_qty -= used
                remaining -= used
                if lot_qty <= 1e-9:
                    lots[trade.ticker].popleft()
                else:
                    lots[trade.ticker][0][0] = lot_qty
            # Allow imported history that starts after an existing position, without crashing.
            realized_gain += proceeds - cost_sold

    rows = []
    for ticker, ticker_lots in lots.items():
        quantity = sum(lot[0] for lot in ticker_lots)
        if quantity <= 1e-9:
            continue
        cost_basis = sum(qty * unit_cost for qty, unit_cost in ticker_lots)
        current_price = prices.get(ticker, np.nan)
        current_value = quantity * current_price if not np.isnan(current_price) else np.nan
        unrealized = current_value - cost_basis if not np.isnan(current_value) else np.nan
        rows.append({
            "Ticker Symbol": ticker,
            "Current Quantity": quantity,
            "Avg Cost Basis": cost_basis / quantity,
            "Current Price": current_price,
            "Current Value": current_value,
            "Unrealized Profit/Gain": unrealized,
            "Unrealized %": (unrealized / cost_basis * 100) if cost_basis else np.nan,
            "Open Cost Basis": cost_basis,
        })
    holdings = pd.DataFrame(rows)
    if not holdings.empty:
        holdings = holdings.sort_values("Current Value", ascending=False, na_position="last").reset_index(drop=True)
    current_value = float(holdings["Current Value"].sum()) if not holdings.empty else 0.0
    if current_value:
        cashflows.append((date.today(), current_value))
    metrics = {
        "total_investment": total_buy_cash,
        "total_sells": total_sell_proceeds,
        "current_value": current_value,
        "total_return": total_sell_proceeds + current_value - total_buy_cash,
        "realized_gain": realized_gain,
        "cashflows": cashflows,
    }
    return holdings, metrics


def xirr(cashflows: list[tuple[date, float]]) -> float | None:
    """Annualized money-weighted return solved with Newton iteration."""
    if len(cashflows) < 2 or not any(v < 0 for _, v in cashflows) or not any(v > 0 for _, v in cashflows):
        return None
    start = min(d for d, _ in cashflows)
    days = np.array([(d - start).days / 365.0 for d, _ in cashflows], dtype=float)
    values = np.array([v for _, v in cashflows], dtype=float)
    rate = 0.10
    try:
        for _ in range(100):
            base = 1 + rate
            f = np.sum(values / base**days)
            derivative = np.sum(-days * values / base ** (days + 1))
            if abs(derivative) < 1e-12:
                return None
            next_rate = rate - f / derivative
            if next_rate <= -0.9999 or not np.isfinite(next_rate):
                return None
            if abs(next_rate - rate) < 1e-8:
                return float(next_rate)
            rate = next_rate
    except (FloatingPointError, OverflowError):
        return None
    return None
