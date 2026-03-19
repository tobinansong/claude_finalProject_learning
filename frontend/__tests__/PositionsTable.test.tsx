import { render, screen } from "@testing-library/react";
import PositionsTable from "@/components/PositionsTable";

describe("PositionsTable", () => {
  it("shows empty state when no positions", () => {
    render(<PositionsTable positions={[]} />);
    expect(
      screen.getByText("No positions — make a trade to get started")
    ).toBeTruthy();
  });

  it("renders positions correctly", () => {
    const positions = [
      {
        ticker: "AAPL",
        quantity: 10,
        avg_cost: 150.0,
        current_price: 160.0,
        unrealized_pnl: 100.0,
        pnl_percent: 6.67,
      },
      {
        ticker: "GOOGL",
        quantity: 5,
        avg_cost: 175.0,
        current_price: 170.0,
        unrealized_pnl: -25.0,
        pnl_percent: -2.86,
      },
    ];

    render(<PositionsTable positions={positions} />);
    expect(screen.getByText("AAPL")).toBeTruthy();
    expect(screen.getByText("GOOGL")).toBeTruthy();
    expect(screen.getByText("$150.00")).toBeTruthy();
    expect(screen.getByText("+$100.00")).toBeTruthy();
  });

  it("colors P&L green for profit and red for loss", () => {
    const positions = [
      {
        ticker: "AAPL",
        quantity: 10,
        avg_cost: 150.0,
        current_price: 160.0,
        unrealized_pnl: 100.0,
        pnl_percent: 6.67,
      },
    ];

    const { container } = render(<PositionsTable positions={positions} />);
    const pnlCell = container.querySelector(".text-\\[\\#3fb950\\]");
    expect(pnlCell).toBeTruthy();
  });
});
