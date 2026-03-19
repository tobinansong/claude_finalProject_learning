"""LLM client using LiteLLM via OpenRouter with Cerebras inference."""

from __future__ import annotations

import json
import os

import litellm

from app.llm.schemas import ChatResponse

MODEL = "openrouter/stepfun/step-3.5-flash:free"


def call_llm(messages: list[dict]) -> ChatResponse:
    """Call the LLM via LiteLLM/OpenRouter with structured output.

    Args:
        messages: OpenAI-format message list (system, user, assistant).

    Returns:
        Parsed ChatResponse with message, trades, and watchlist_changes.

    Raises:
        ValueError: If the LLM response cannot be parsed.
        Exception: On API errors from LiteLLM/OpenRouter.
    """
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY environment variable is not set")

    response = litellm.completion(
        model=MODEL,
        messages=messages,
        response_format=ChatResponse,
        api_key=api_key,
        extra_body={},
    )

    content = response.choices[0].message.content
    if content is None:
        raise ValueError("LLM returned empty content")

    # Parse the JSON response into our Pydantic model
    try:
        parsed = json.loads(content)
        return ChatResponse.model_validate(parsed)
    except (json.JSONDecodeError, Exception) as e:
        raise ValueError(f"Failed to parse LLM response: {e}") from e
