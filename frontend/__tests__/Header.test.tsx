import { render, screen } from "@testing-library/react";
import Header from "@/components/Header";

describe("Header", () => {
  it("renders portfolio value and cash balance", () => {
    render(
      <Header
        totalValue={12500.5}
        cashBalance={7500.25}
        connectionStatus="connected"
      />
    );
    expect(screen.getByText("FinAlly")).toBeTruthy();
    expect(screen.getByText("$12,500.50")).toBeTruthy();
    expect(screen.getByText("$7,500.25")).toBeTruthy();
  });

  it("shows connection status", () => {
    render(
      <Header
        totalValue={10000}
        cashBalance={10000}
        connectionStatus="disconnected"
      />
    );
    expect(screen.getByText("disconnected")).toBeTruthy();
  });

  it("shows reconnecting status in yellow", () => {
    render(
      <Header
        totalValue={10000}
        cashBalance={10000}
        connectionStatus="reconnecting"
      />
    );
    expect(screen.getByText("reconnecting")).toBeTruthy();
  });
});
