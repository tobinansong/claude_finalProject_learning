"""Tests for the chat endpoint."""


async def test_chat_returns_response(client):
    resp = await client.post("/api/chat", json={"message": "Hello"})
    assert resp.status_code == 200
    data = resp.json()
    assert "message" in data
    assert "trades_executed" in data
    assert "watchlist_changes" in data
    assert "errors" in data


async def test_chat_requires_message(client):
    resp = await client.post("/api/chat", json={})
    assert resp.status_code == 422
