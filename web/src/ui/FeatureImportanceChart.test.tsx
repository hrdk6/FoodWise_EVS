// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeAll, describe, expect, it } from "vitest";

import { FeatureImportanceChart, type FeatureImportanceItem } from "./FeatureImportanceChart";

beforeAll(() => {
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
});

afterEach(() => {
  cleanup();
});

const LINEAR_ITEMS: FeatureImportanceItem[] = [
  { feature: "is_vacation", label: "Vacation break", group: "calendar", importance: 0.24, raw: 0.65, direction: "negative", coefficient: -0.65 },
  { feature: "log_footfall_mean7", label: "7-day footfall (log)", group: "footfall", importance: 0.18, raw: 0.49, direction: "negative", coefficient: -0.49 },
  { feature: "rain_prob|snacks", label: "Rain probability (Snacks)", group: "weather", importance: 0.12, raw: 0.33, direction: "positive", coefficient: 0.33 },
  { feature: "is_holiday", label: "Campus holiday", group: "calendar", importance: 0.1, raw: 0.27, direction: "negative", coefficient: -0.27 },
];

const LGBM_ITEMS: FeatureImportanceItem[] = [
  { feature: "is_holiday", label: "Campus holiday", group: "calendar", importance: 0.35, raw: 18.4, direction: null, coefficient: null },
  { feature: "footfall_mean7", label: "7-day average footfall", group: "footfall", importance: 0.25, raw: 13.1, direction: null, coefficient: null },
  { feature: "rain_prob", label: "Rain probability", group: "weather", importance: 0.15, raw: 7.9, direction: null, coefficient: null },
];

describe("FeatureImportanceChart", () => {
  it("renders nothing when items are empty", () => {
    const { container } = render(<FeatureImportanceChart items={[]} />);
    expect(container.firstChild).toBeNull();
  });

  it("renders directional legend and table view for linear models", () => {
    render(<FeatureImportanceChart items={LINEAR_ITEMS} method="standardized_coefficient" />);
    expect(screen.getByText("Feature importance")).toBeTruthy();
    expect(screen.getByText("Increases demand (+)")).toBeTruthy();
    expect(screen.getByText("Reduces demand (−)")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /show table/i }));
    expect(screen.getByText("Vacation break")).toBeTruthy();
    expect(screen.getByText("is_vacation")).toBeTruthy();
    expect(screen.getByText("24.0%")).toBeTruthy();
    expect(screen.getAllByText("Reduces")).toHaveLength(3);
    expect(screen.getAllByText("Increases")).toHaveLength(1);
  });

  it("switches to grouped view and aggregates signal groups", () => {
    render(<FeatureImportanceChart items={LINEAR_ITEMS} method="standardized_coefficient" />);
    fireEvent.click(screen.getByRole("radio", { name: "By group" }));
    fireEvent.click(screen.getByRole("button", { name: /show table/i }));
    // Calendar has is_vacation (24%) + is_holiday (10%) = 34.0%
    expect(screen.getByText("Calendar & events")).toBeTruthy();
    expect(screen.getByText("34.0%")).toBeTruthy();
  });

  it("renders split gain legend and table for LightGBM", () => {
    render(<FeatureImportanceChart items={LGBM_ITEMS} method="gain" title="Champion drivers" />);
    expect(screen.getByText("Champion drivers")).toBeTruthy();
    expect(screen.getByText("Relative tree split gain")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /show table/i }));
    expect(screen.getByText("Split gain")).toBeTruthy();
    expect(screen.getByText("Campus holiday")).toBeTruthy();
    expect(screen.getByText("35.0%")).toBeTruthy();
  });
});
