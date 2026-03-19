"""Tests for the watchlist endpoints."""


async def test_get_watchlist_returns_default_tickers(client):
    resp = await client.get("/api/watchlist")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 10
    tickers = [item["ticker"] for item in data]
    assert "AAPL" in tickers
    assert "NFLX" in tickers


async def test_get_watchlist_includes_prices(client):
    resp = await client.get("/api/watchlist")
    data = resp.json()
    aapl = next(item for item in data if item["ticker"] == "AAPL")
    assert aapl["price"] == 190.50


async def test_add_ticker(client):
    resp = await client.post("/api/watchlist", json={"ticker": "PYPL"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["ticker"] == "PYPL"

    # Verify it shows up in the list
    resp = await client.get("/api/watchlist")
    tickers = [item["ticker"] for item in resp.json()]
    assert "PYPL" in tickers


async def test_add_ticker_normalizes_case(client):
    resp = await client.post("/api/watchlist", json={"ticker": "pypl"})
    assert resp.status_code == 201
    assert resp.json()["ticker"] == "PYPL"


async def test_add_duplicate_ticker_returns_409(client):
    resp = await client.post("/api/watchlist", json={"ticker": "AAPL"})
    assert resp.status_code == 409


async def test_add_empty_ticker_returns_400(client):
    resp = await client.post("/api/watchlist", json={"ticker": "  "})
    assert resp.status_code == 400


async def test_remove_ticker(client):
    resp = await client.delete("/api/watchlist/AAPL")
    assert resp.status_code == 200
    assert resp.json()["removed"] is True

    # Verify it's gone
    resp = await client.get("/api/watchlist")
    tickers = [item["ticker"] for item in resp.json()]
    assert "AAPL" not in tickers


async def test_remove_nonexistent_ticker_returns_404(client):
    resp = await client.delete("/api/watchlist/ZZZZZ")
    assert resp.status_code == 404
