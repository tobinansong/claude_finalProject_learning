"""Tests for the portfolio endpoints."""


async def test_get_portfolio_initial_state(client):
    resp = await client.get("/api/portfolio")
    assert resp.status_code == 200
    data = resp.json()
    assert data["cash_balance"] == 10000.0
    assert data["positions"] == []
    assert data["total_value"] == 10000.0


async def test_buy_shares(client):
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    assert resp.status_code == 200
    trade = resp.json()
    assert trade["ticker"] == "AAPL"
    assert trade["side"] == "buy"
    assert trade["quantity"] == 10
    assert trade["price"] == 190.50
    assert trade["total"] == 1905.00

    # Check portfolio
    resp = await client.get("/api/portfolio")
    data = resp.json()
    assert data["cash_balance"] == 10000.0 - 1905.0
    assert len(data["positions"]) == 1
    assert data["positions"][0]["ticker"] == "AAPL"
    assert data["positions"][0]["quantity"] == 10


async def test_buy_insufficient_cash(client):
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "NVDA", "quantity": 100, "side": "buy"},
    )
    assert resp.status_code == 400
    assert "Insufficient cash" in resp.json()["detail"]


async def test_sell_shares(client):
    # Buy first
    await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    # Sell
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 5, "side": "sell"},
    )
    assert resp.status_code == 200
    trade = resp.json()
    assert trade["side"] == "sell"
    assert trade["quantity"] == 5

    # Check portfolio
    resp = await client.get("/api/portfolio")
    data = resp.json()
    assert data["positions"][0]["quantity"] == 5


async def test_sell_all_shares_removes_position(client):
    await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "sell"},
    )
    assert resp.status_code == 200

    resp = await client.get("/api/portfolio")
    assert resp.json()["positions"] == []
    assert resp.json()["cash_balance"] == 10000.0  # full cash back


async def test_sell_insufficient_shares(client):
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 5, "side": "sell"},
    )
    assert resp.status_code == 400
    assert "Insufficient shares" in resp.json()["detail"]


async def test_sell_more_than_owned(client):
    await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 15, "side": "sell"},
    )
    assert resp.status_code == 400


async def test_buy_no_price_available(client):
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "ZZZZZ", "quantity": 1, "side": "buy"},
    )
    assert resp.status_code == 400
    assert "No price available" in resp.json()["detail"]


async def test_invalid_side(client):
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 1, "side": "short"},
    )
    assert resp.status_code == 422


async def test_negative_quantity(client):
    resp = await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": -5, "side": "buy"},
    )
    assert resp.status_code == 422


async def test_buy_updates_avg_cost(client):
    # Buy 10 at 190.50
    await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    # Update price and buy more
    from tests.api.conftest import PriceCache

    # The cache already has AAPL at 190.50 — buy again at same price
    await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    resp = await client.get("/api/portfolio")
    pos = resp.json()["positions"][0]
    assert pos["quantity"] == 20
    assert pos["avg_cost"] == 190.50  # same price both times


async def test_trade_creates_snapshot(client):
    await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    resp = await client.get("/api/portfolio/history")
    assert resp.status_code == 200
    history = resp.json()
    assert len(history) >= 1


async def test_portfolio_history_empty_initially(client):
    resp = await client.get("/api/portfolio/history")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_portfolio_unrealized_pnl(client, price_cache):
    # Buy 10 AAPL at 190.50
    await client.post(
        "/api/portfolio/trade",
        json={"ticker": "AAPL", "quantity": 10, "side": "buy"},
    )
    # Simulate price increase
    price_cache.update("AAPL", 200.00)

    resp = await client.get("/api/portfolio")
    data = resp.json()
    pos = data["positions"][0]
    assert pos["current_price"] == 200.00
    assert pos["unrealized_pnl"] == 95.0  # (200 - 190.50) * 10
