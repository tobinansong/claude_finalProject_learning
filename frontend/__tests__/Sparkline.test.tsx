import { render } from "@testing-library/react";
import Sparkline from "@/components/Sparkline";

describe("Sparkline", () => {
  it("renders empty SVG with less than 2 data points", () => {
    const { container } = render(<Sparkline data={[]} />);
    const svg = container.querySelector("svg");
    expect(svg).toBeTruthy();
    expect(svg?.querySelector("polyline")).toBeNull();
  });

  it("renders polyline with data", () => {
    const data = [
      { time: 1, price: 100 },
      { time: 2, price: 105 },
      { time: 3, price: 103 },
    ];
    const { container } = render(<Sparkline data={data} />);
    const polyline = container.querySelector("polyline");
    expect(polyline).toBeTruthy();
    expect(polyline?.getAttribute("points")).toBeTruthy();
  });

  it("uses green stroke for upward trend", () => {
    const data = [
      { time: 1, price: 100 },
      { time: 2, price: 110 },
    ];
    const { container } = render(<Sparkline data={data} />);
    const polyline = container.querySelector("polyline");
    expect(polyline?.getAttribute("stroke")).toBe("#3fb950");
  });

  it("uses red stroke for downward trend", () => {
    const data = [
      { time: 1, price: 110 },
      { time: 2, price: 100 },
    ];
    const { container } = render(<Sparkline data={data} />);
    const polyline = container.querySelector("polyline");
    expect(polyline?.getAttribute("stroke")).toBe("#f85149");
  });
});
