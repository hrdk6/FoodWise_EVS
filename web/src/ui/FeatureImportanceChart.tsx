import { type ReactNode, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { Schemas } from "@/api/client";
import { fmtNum, fmtPct } from "@/lib/format";
import { C, ChartFrame, LegendItem, TooltipBox, axisProps } from "@/ui/charts";
import { Segmented } from "@/ui/primitives";

export type FeatureImportanceItem = Schemas["FeatureImportance"];

const GROUP_LABEL: Record<string, string> = {
  history: "Dish history",
  footfall: "Footfall",
  calendar: "Calendar & events",
  weather: "Weather",
  menu: "Menu & meal",
  rsvp: "RSVPs",
  feedback: "Student feedback",
  other: "Other",
};

const METHOD_EXPLAIN: Record<string, string> = {
  standardized_coefficient: "Share of standardized coefficient magnitude (|β|) on log demand ratio.",
  gain: "Share of total tree split gain across LightGBM trees.",
  split: "Share of tree splits across LightGBM trees.",
};

type ViewMode = "features" | "groups";

type FeatureRow = FeatureImportanceItem & {
  kind: "feature";
  key: string;
  shortLabel: string;
  groupLabel: string;
  color: string;
};

type GroupRow = {
  kind: "group";
  key: string;
  group: string;
  label: string;
  shortLabel: string;
  importance: number;
  count: number;
  topFeature: string;
  topImp: number;
  color: string;
};

type ChartRow = FeatureRow | GroupRow;

function truncate(text: string, max: number) {
  return text.length > max ? `${text.slice(0, max - 1)}…` : text;
}

export function FeatureImportanceChart({
  items,
  method,
  title = "Feature importance",
  compact = false,
  className,
}: {
  items: FeatureImportanceItem[];
  method?: string | null;
  title?: ReactNode;
  compact?: boolean;
  className?: string;
}) {
  const [view, setView] = useState<ViewMode>("features");
  const limit = compact ? 10 : 12;
  const maxLabelChars = compact ? 24 : 29;

  const isDirectional = useMemo(
    () => items.some((x) => x.direction === "positive" || x.direction === "negative"),
    [items],
  );

  const featureRows: FeatureRow[] = useMemo(
    () =>
      items.slice(0, limit).map((item) => ({
        ...item,
        kind: "feature" as const,
        key: item.feature,
        shortLabel: truncate(item.label, maxLabelChars),
        groupLabel: GROUP_LABEL[item.group] ?? item.group,
        color: isDirectional ? (item.direction === "positive" ? C.turmeric : C.blue) : C.blue,
      })),
    [items, limit, maxLabelChars, isDirectional],
  );

  const groupRows: GroupRow[] = useMemo(() => {
    const map = new Map<string, { group: string; importance: number; count: number; topFeature: string; topImp: number }>();
    for (const item of items) {
      const existing = map.get(item.group);
      if (existing) {
        existing.importance += item.importance;
        existing.count += 1;
        if (item.importance > existing.topImp) {
          existing.topFeature = item.label;
          existing.topImp = item.importance;
        }
      } else {
        map.set(item.group, {
          group: item.group,
          importance: item.importance,
          count: 1,
          topFeature: item.label,
          topImp: item.importance,
        });
      }
    }
    return [...map.values()]
      .sort((a, b) => b.importance - a.importance)
      .map((g) => {
        const label = GROUP_LABEL[g.group] ?? g.group;
        return {
          ...g,
          kind: "group" as const,
          key: g.group,
          label,
          shortLabel: truncate(label, maxLabelChars),
          color: C.blue,
        };
      });
  }, [items, maxLabelChars]);

  if (!items.length) return null;

  const rows: ChartRow[] = view === "features" ? featureRows : groupRows;
  const topCoverage = featureRows.reduce((acc, r) => acc + r.importance, 0);
  const maxVal = Math.max(...rows.map((r) => r.importance), 0.05);
  const xMax = Math.min(1, Math.ceil((maxVal * 1.18) * 20) / 20);
  const height = Math.max(compact ? 210 : 250, rows.length * 30 + 36);

  const methodNote = (method && METHOD_EXPLAIN[method]) || "Relative contribution of each input signal.";
  const sub =
    view === "features"
      ? `${methodNote} ${
          items.length > limit
            ? `Showing top ${featureRows.length} of ${items.length} active features (${fmtPct(topCoverage, 0)} of total weight).`
            : `All ${items.length} active features.`
        }`
      : `${methodNote} Combined across all ${items.length} active features by signal source.`;

  const table =
    view === "features"
      ? {
          columns: isDirectional
            ? ["Feature", "Signal group", "Importance", "Direction", "Std. coef", "Key"]
            : ["Feature", "Signal group", "Importance", method === "split" ? "Splits" : "Split gain", "Key"],
          rows: items.map((x) =>
            isDirectional
              ? [
                  x.label,
                  GROUP_LABEL[x.group] ?? x.group,
                  fmtPct(x.importance, 1),
                  x.direction === "positive" ? "Increases" : "Reduces",
                  x.coefficient != null ? `${x.coefficient >= 0 ? "+" : "−"}${Math.abs(x.coefficient).toFixed(3)}` : "–",
                  x.feature,
                ]
              : [
                  x.label,
                  GROUP_LABEL[x.group] ?? x.group,
                  fmtPct(x.importance, 1),
                  fmtNum(x.raw, method === "split" ? 0 : 2),
                  x.feature,
                ],
          ),
        }
      : {
          columns: ["Signal group", "Importance", "Active features", "Top feature"],
          rows: groupRows.map((g) => [g.label, fmtPct(g.importance, 1), g.count, g.topFeature]),
        };

  const legend =
    view === "features" && isDirectional ? (
      <>
        <LegendItem color={C.turmeric} kind="bar" label="Increases demand (+)" />
        <LegendItem color={C.blue} kind="bar" label="Reduces demand (−)" />
      </>
    ) : (
      <LegendItem
        color={C.blue}
        kind="bar"
        label={
          view === "groups"
            ? "Combined importance share"
            : method === "split"
              ? "Relative split share"
              : "Relative tree split gain"
        }
      />
    );

  return (
    <ChartFrame
      title={title}
      sub={sub}
      legend={legend}
      controls={
        <Segmented
          label="Feature importance view"
          size="sm"
          value={view}
          onChange={setView}
          options={[
            { value: "features", label: "Top features" },
            { value: "groups", label: "By group" },
          ]}
        />
      }
      table={table}
      height={height}
      className={className}
    >
      <ResponsiveContainer>
        <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 52, bottom: 0, left: 4 }}>
          <CartesianGrid horizontal={false} stroke={C.grid} />
          <XAxis
            type="number"
            {...axisProps}
            domain={[0, xMax]}
            tickFormatter={(v) => `${Math.round(Number(v) * 100)}%`}
          />
          <YAxis
            type="category"
            dataKey="shortLabel"
            {...axisProps}
            width={compact ? 172 : 204}
            interval={0}
            tick={{ fill: "#1c2a4a", fontSize: 12, fontFamily: "inherit" }}
          />
          <Tooltip
            cursor={{ fill: "rgb(28 42 74 / 0.05)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const row = payload[0].payload as ChartRow;
              if (row.kind === "group") {
                return (
                  <TooltipBox
                    title={row.label}
                    rows={[
                      { label: "Combined share", value: fmtPct(row.importance, 1), color: C.blue },
                      { label: "Active features", value: fmtNum(row.count) },
                      { label: "Top driver", value: row.topFeature },
                    ]}
                  />
                );
              }
              return (
                <TooltipBox
                  title={row.label}
                  rows={[
                    { label: "Importance", value: fmtPct(row.importance, 1), color: row.color },
                    { label: "Signal group", value: row.groupLabel },
                    ...(row.coefficient != null
                      ? [
                          {
                            label: "Standardized coef.",
                            value: `${row.coefficient >= 0 ? "+" : "−"}${Math.abs(row.coefficient).toFixed(3)} (${
                              row.direction === "positive" ? "raises" : "lowers"
                            })`,
                          },
                        ]
                      : [
                          {
                            label: method === "split" ? "Tree splits" : "Split gain",
                            value: fmtNum(row.raw, method === "split" ? 0 : 2),
                          },
                        ]),
                    { label: "Feature key", value: row.feature },
                  ]}
                />
              );
            }}
          />
          <Bar dataKey="importance" radius={[0, 4, 4, 0]} barSize={18} isAnimationActive={false}>
            {rows.map((r) => (
              <Cell key={r.key} fill={r.color} />
            ))}
            <LabelList
              dataKey="importance"
              position="right"
              formatter={(v: unknown) => fmtPct(Number(v), 1)}
              style={{ fill: C.axis, fontSize: 12, fontVariantNumeric: "tabular-nums" }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
