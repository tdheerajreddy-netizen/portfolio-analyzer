# Stock Analyst Agent

Streamlit portfolio tracker for US equities with live Yahoo Finance prices and a Groq-powered analyst.

## Setup (uv only)

```bash
uv venv
uv sync
cp .env.example .env
# Add GROQ_API_KEY to .env
uv run streamlit run app.py
```

## CSV requirements

Upload a transaction CSV with a header row. The app recognizes common variations of these required fields:

| Meaning | Examples |
| --- | --- |
| Trade date | `Date`, `Trade Date`, `Transaction Date` |
| Ticker | `Ticker`, `Symbol`, `Ticker Symbol` |
| Transaction type | `Type`, `Action`, `Transaction Type` (`BUY` / `SELL`) |
| Quantity | `Quantity`, `Shares`, `Units` |
| Price per share | `Price`, `Price Per Share`, `Trade Price` |

Optional `Fees`/`Commission` are included in buy cost basis and deducted from sale proceeds. A `Total`/`Amount` column is used as a fallback when a per-share price is absent.
