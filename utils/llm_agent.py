"""Groq client and focused prompts for the portfolio analyst."""

from __future__ import annotations

import os
from typing import Any

from groq import Groq


MODEL = "llama-3.3-70b-versatile"
PLACEHOLDER_KEYS = {"", "your_groq_api_key_here", "your-api-key", "your_api_key"}


def _api_key() -> str:
    return os.getenv("GROQ_API_KEY", "").strip()


def groq_available() -> bool:
    return _api_key().lower() not in PLACEHOLDER_KEYS


def portfolio_context(holdings: list[dict[str, Any]], metrics: dict[str, Any], transactions: list[dict[str, Any]]) -> str:
    return (
        f"Current holdings: {holdings}\n"
        f"Performance metrics: {metrics}\n"
        f"Transaction history: {transactions}"
    )


def ask_groq(messages: list[dict[str, str]], context: str) -> str:
    if not groq_available():
        raise RuntimeError(
            "GROQ_API_KEY is missing or still set to the example value. "
            "Replace it in .env with a key from console.groq.com/keys, then restart Streamlit."
        )
    system = (
        "You are a helpful US stock portfolio analyst. Use only the supplied portfolio context for "
        "personalized claims. Be concise, factual, and educational; do not present output as financial advice. "
        "If market-move data is absent, say so rather than inventing a reason.\n\n" + context
    )
    client = Groq(api_key=_api_key())
    completion = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, *messages],
        temperature=0.25,
        max_tokens=500,
    )
    return completion.choices[0].message.content or "I couldn't generate an analysis."


def health_summary(context: str) -> str:
    return ask_groq(
        [{"role": "user", "content": "In exactly 2–3 sentences, summarize portfolio health and concentration risk."}],
        context,
    )
