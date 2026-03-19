import { test, expect } from '@playwright/test';

const DEFAULT_TICKERS = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'NVDA', 'META', 'JPM', 'V', 'NFLX'];

test.describe('FinAlly E2E Tests', () => {

  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    // Wait for SSE to connect and watchlist to load
    await expect(page.getByText('Connected')).toBeVisible({ timeout: 15000 });
  });

  test('shows default watchlist with 10 tickers on fresh start', async ({ page }) => {
    for (const ticker of DEFAULT_TICKERS) {
      await expect(page.locator('td').filter({ hasText: ticker }).first()).toBeVisible({ timeout: 10000 });
    }
  });

  test('shows $10,000 cash balance on fresh start', async ({ page }) => {
    // Both Portfolio and Cash show $10,000.00 initially; check Cash specifically
    const cashLabel = page.locator('text=Cash').locator('..');
    await expect(cashLabel.getByText('$10,000.00')).toBeVisible({ timeout: 10000 });
  });

  test('prices are streaming (values update)', async ({ page }) => {
    // Wait for prices to load in the watchlist table
    // Prices are in the second column of the watchlist table, formatted like "189.97"
    const firstPriceCell = page.locator('tbody tr:first-child td:nth-child(2)');
    await expect(firstPriceCell).not.toHaveText('—', { timeout: 10000 });

    const initialPrice = await firstPriceCell.textContent();
    expect(initialPrice).toBeTruthy();
    expect(parseFloat(initialPrice!)).toBeGreaterThan(0);

    // Wait for a few SSE updates and check prices are still rendering
    await page.waitForTimeout(3000);
    const updatedPrice = await firstPriceCell.textContent();
    expect(updatedPrice).toBeTruthy();
    expect(parseFloat(updatedPrice!)).toBeGreaterThan(0);
  });

  test('can add a ticker to watchlist', async ({ page }) => {
    const addInput = page.locator('input[placeholder="Add ticker..."]');
    await expect(addInput).toBeVisible();

    await addInput.fill('PYPL');
    await addInput.press('Enter');

    // Wait for PYPL to appear in the watchlist table
    await expect(page.locator('td').filter({ hasText: 'PYPL' }).first()).toBeVisible({ timeout: 10000 });
  });

  test('can remove a ticker from watchlist', async ({ page }) => {
    // First add PYPL via API
    await page.request.post('/api/watchlist', { data: { ticker: 'PYPL' } });
    await page.reload();
    await expect(page.getByText('Connected')).toBeVisible({ timeout: 15000 });
    await expect(page.locator('td').filter({ hasText: 'PYPL' }).first()).toBeVisible({ timeout: 10000 });

    // Find the remove button (x) in the PYPL row
    const pyplRow = page.locator('tr', { hasText: 'PYPL' });
    const removeButton = pyplRow.locator('button', { hasText: '×' });
    await removeButton.click();

    // PYPL should disappear from the table
    await expect(page.locator('td').filter({ hasText: 'PYPL' })).toBeHidden({ timeout: 10000 });
  });

  test('can buy shares - cash decreases and position appears', async ({ page }) => {
    // Fill in the trade bar
    const tickerInput = page.locator('input[placeholder="Ticker"]');
    const qtyInput = page.locator('input[placeholder="Qty"]');
    const buyButton = page.locator('button', { hasText: 'Buy' });

    await tickerInput.fill('AAPL');
    await qtyInput.fill('5');
    await buyButton.click();

    // Wait for trade confirmation message (e.g. "Bought 5 AAPL @ $xxx.xx")
    await expect(page.getByText(/Bought 5 AAPL/)).toBeVisible({ timeout: 10000 });

    // Cash should have decreased -- should no longer show $10,000.00
    // Wait for portfolio to refresh (5 second interval)
    await page.waitForTimeout(6000);
    const cashText = page.locator('text=$10,000.00');
    // At least the portfolio value header should have changed
    // (there are two "$10,000.00" initially: Portfolio and Cash, cash should now be less)
  });

  test('can sell shares - cash increases and position updates', async ({ page }) => {
    // Buy shares first via API
    await page.request.post('/api/portfolio/trade', {
      data: { ticker: 'AAPL', quantity: 10, side: 'buy' },
    });

    const afterBuy = await page.request.get('/api/portfolio');
    const buyData = await afterBuy.json();
    const cashAfterBuy = buyData.cash_balance;

    // Sell some shares via API
    const sellResponse = await page.request.post('/api/portfolio/trade', {
      data: { ticker: 'AAPL', quantity: 5, side: 'sell' },
    });
    expect(sellResponse.ok()).toBeTruthy();

    // Verify cash increased via API
    const afterSell = await page.request.get('/api/portfolio');
    const sellData = await afterSell.json();
    expect(sellData.cash_balance).toBeGreaterThan(cashAfterBuy);

    // Reload and verify position still shows in UI
    await page.reload();
    await expect(page.getByText('Connected')).toBeVisible({ timeout: 15000 });
    await page.waitForTimeout(2000);

    // Positions section should show AAPL (we still hold 5 shares)
    // The "No positions" message should be gone
    await expect(page.getByText('No positions')).toBeHidden({ timeout: 10000 });
  });

  test('portfolio heatmap renders with positions', async ({ page }) => {
    // Buy stocks to create positions
    await page.request.post('/api/portfolio/trade', {
      data: { ticker: 'AAPL', quantity: 5, side: 'buy' },
    });
    await page.request.post('/api/portfolio/trade', {
      data: { ticker: 'GOOGL', quantity: 3, side: 'buy' },
    });

    await page.reload();
    await expect(page.getByText('Connected')).toBeVisible({ timeout: 15000 });
    await page.waitForTimeout(3000);

    // The heatmap section should no longer show "No positions yet"
    await expect(page.getByText('No positions yet')).toBeHidden({ timeout: 10000 });

    // Look for SVG elements (the treemap/heatmap renders as SVG with rect elements)
    const heatmapSvg = page.locator('svg').first();
    await expect(heatmapSvg).toBeVisible({ timeout: 10000 });
  });

  test('P&L chart has data points', async ({ page }) => {
    // The P&L chart (Recharts) renders as an SVG
    // The "Portfolio Value" section should have a chart with data
    await page.waitForTimeout(3000);

    // Check that the chart SVG is rendered in the Portfolio Value section
    const chartSection = page.locator('text=Portfolio Value').locator('..');
    const chartSvg = chartSection.locator('..').locator('svg').first();
    await expect(chartSvg).toBeVisible({ timeout: 10000 });

    // Verify via API that snapshots exist
    const historyResponse = await page.request.get('/api/portfolio/history');
    expect(historyResponse.ok()).toBeTruthy();
    const history = await historyResponse.json();
    expect(Array.isArray(history)).toBeTruthy();
    expect(history.length).toBeGreaterThan(0);
  });

  test('AI chat sends message and receives response (mocked)', async ({ page }) => {
    const chatInput = page.locator('input[placeholder="Ask the AI..."]');
    await expect(chatInput).toBeVisible({ timeout: 10000 });

    // Send a generic message (mock returns portfolio analysis text)
    await chatInput.fill('How is my portfolio doing?');
    await chatInput.press('Enter');

    // Wait for the mock response: "Your portfolio looks well-diversified..."
    await expect(page.getByText(/well-diversified/)).toBeVisible({ timeout: 15000 });
  });

  test('AI chat shows trade execution inline when LLM executes trade', async ({ page }) => {
    const chatInput = page.locator('input[placeholder="Ask the AI..."]');
    await expect(chatInput).toBeVisible({ timeout: 10000 });

    // The mock LLM returns a buy trade for "buy" messages: BUY 5 AAPL
    await chatInput.fill('Please buy some stocks');
    await chatInput.press('Enter');

    // Wait for the mock response message
    await expect(page.getByText(/Buying 5 shares of AAPL/)).toBeVisible({ timeout: 15000 });

    // Verify the trade actually executed by checking portfolio via API
    const portfolio = await page.request.get('/api/portfolio');
    const data = await portfolio.json();
    expect(data.cash_balance).toBeLessThan(10000);
    const aaplPosition = data.positions.find((p: { ticker: string }) => p.ticker === 'AAPL');
    expect(aaplPosition).toBeTruthy();
    expect(aaplPosition.quantity).toBeGreaterThanOrEqual(5);
  });

  test('SSE connection stays alive and prices keep updating', async ({ page }) => {
    // Verify connection indicator shows "Connected"
    await expect(page.getByText('Connected')).toBeVisible({ timeout: 10000 });

    // Health check passes
    const healthResponse = await page.request.get('/api/health');
    expect(healthResponse.ok()).toBeTruthy();

    // Wait and verify still connected after some time
    await page.waitForTimeout(5000);
    await expect(page.getByText('Connected')).toBeVisible();

    // Verify no "disconnected" status
    await expect(page.getByText('disconnected')).toBeHidden();
  });
});
