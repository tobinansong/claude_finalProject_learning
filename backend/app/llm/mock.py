"""Mock LLM for deterministic testing (LLM_MOCK=true)."""

from __future__ import annotations

from app.llm.schemas import ChatResponse, TradeAction, WatchlistChange


def call_llm_mock(messages: list[dict]) -> ChatResponse:
    """Return deterministic responses based on user message content.

    Rules:
    - If message contains "buy": trade action to buy 5 shares of AAPL
    - If message contains "sell": trade action to sell 5 shares of AAPL
    - If message contains "add": watchlist add action for PYPL
    - If message contains "remove": watchlist remove action for PYPL
    - Otherwise: helpful portfolio message with no actions
    """
    # Get the last user message
    user_message = ""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            user_message = msg.get("content", "").lower()
            break

    if "buy" in user_message:
        return ChatResponse(
            message="Buying 5 shares of AAPL at the current market price.",
            trades=[TradeAction(ticker="AAPL", side="buy", quantity=5)],
            watchlist_changes=[],
        )

    if "sell" in user_message:
        return ChatResponse(
            message="Selling 5 shares of AAPL at the current market price.",
            trades=[TradeAction(ticker="AAPL", side="sell", quantity=5)],
            watchlist_changes=[],
        )

    if "add" in user_message:
        return ChatResponse(
            message="Adding PYPL to your watchlist.",
            trades=[],
            watchlist_changes=[WatchlistChange(ticker="PYPL", action="add")],
        )

    if "remove" in user_message:
        return ChatResponse(
            message="Removing PYPL from your watchlist.",
            trades=[],
            watchlist_changes=[WatchlistChange(ticker="PYPL", action="remove")],
        )

    return ChatResponse(
        message="Your portfolio looks well-diversified. You have positions across tech and financial sectors. Consider reviewing your allocation if you'd like to rebalance.",
        trades=[],
        watchlist_changes=[],
    )
