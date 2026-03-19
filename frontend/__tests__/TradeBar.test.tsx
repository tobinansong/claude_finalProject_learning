import { render, screen, fireEvent } from "@testing-library/react";
import TradeBar from "@/components/TradeBar";

describe("TradeBar", () => {
  it("renders ticker and quantity inputs with buy/sell buttons", () => {
    render(<TradeBar onTradeComplete={jest.fn()} />);
    expect(screen.getByPlaceholderText("Ticker")).toBeTruthy();
    expect(screen.getByPlaceholderText("Qty")).toBeTruthy();
    expect(screen.getByText("Buy")).toBeTruthy();
    expect(screen.getByText("Sell")).toBeTruthy();
  });

  it("shows error for empty inputs", () => {
    render(<TradeBar onTradeComplete={jest.fn()} />);
    fireEvent.click(screen.getByText("Buy"));
    expect(
      screen.getByText("Enter valid ticker and quantity")
    ).toBeTruthy();
  });
});
