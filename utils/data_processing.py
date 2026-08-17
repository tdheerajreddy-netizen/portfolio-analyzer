"""CSV validation and normalization for transaction history."""

from __future__ import annotations

import re
from io import BytesIO

import pandas as pd


FIELD_ALIASES = {
    "date": {"date", "trade date", "transaction date", "transactiondate", "order date"},
    "ticker": {"ticker", "symbol", "ticker symbol", "stock", "security"},
    "type": {"type", "action", "transaction type", "transactiontype", "side"},
    "quantity": {"quantity", "qty", "shares", "units"},
    "price": {"price", "price per share", "trade price", "share price", "unit price"},
    "fees": {"fees", "fee", "commission", "commissions", "brokerage"},
    "total": {"total", "amount", "net amount", "proceeds", "value"},
}


def _clean_name(value: str) -> str:
    return re.sub(r"[_\-]+", " ", str(value).strip().lower())


def _find_columns(columns: pd.Index) -> dict[str, str]:
    found: dict[str, str] = {}
    for column in columns:
        normalized = _clean_name(column)
        for target, aliases in FIELD_ALIASES.items():
            if target not in found and normalized in aliases:
                found[target] = column
    return found


def _number(series: pd.Series) -> pd.Series:
    return pd.to_numeric(
        series.astype(str).str.replace(r"[$,()]", "", regex=True).str.strip(), errors="coerce"
    ).abs()


def load_transactions(uploaded_file: BytesIO) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str]]:
    """Return display dataframe, normalized transactions, and original column mapping."""
    display_df = pd.read_csv(uploaded_file)
    mapping = _find_columns(display_df.columns)
    missing = [field for field in ("date", "ticker", "type", "quantity") if field not in mapping]
    if "price" not in mapping and "total" not in mapping:
        missing.append("price (or total/amount)")
    if missing:
        raise ValueError(
            "Missing required column(s): " + ", ".join(missing) + ". See the CSV requirements in the sidebar."
        )

    normalized = pd.DataFrame(index=display_df.index)
    normalized["date"] = pd.to_datetime(display_df[mapping["date"]], errors="coerce")
    normalized["ticker"] = display_df[mapping["ticker"]].astype(str).str.upper().str.strip()
    normalized["type"] = display_df[mapping["type"]].astype(str).str.upper().str.strip()
    normalized["quantity"] = _number(display_df[mapping["quantity"]])
    normalized["fees"] = _number(display_df[mapping["fees"]]) if "fees" in mapping else 0.0
    normalized["fees"] = normalized["fees"].fillna(0.0)
    if "price" in mapping:
        normalized["price"] = _number(display_df[mapping["price"]])
    else:
        normalized["price"] = _number(display_df[mapping["total"]]) / normalized["quantity"]

    buy_values = {"BUY", "BOUGHT", "PURCHASE", "PURCHASED"}
    sell_values = {"SELL", "SOLD", "SALE"}
    normalized["type"] = normalized["type"].replace({value: "BUY" for value in buy_values})
    normalized["type"] = normalized["type"].replace({value: "SELL" for value in sell_values})
    invalid = normalized[
        normalized[["date", "quantity", "price"]].isna().any(axis=1)
        | ~normalized["type"].isin(["BUY", "SELL"])
        | (normalized["ticker"] == "")
        | (normalized["quantity"] <= 0)
    ]
    if not invalid.empty:
        raise ValueError("The CSV has invalid dates, tickers, transaction types, quantities, or prices.")

    normalized = normalized.sort_values("date", kind="stable").reset_index(drop=True)
    return display_df, normalized, mapping
