"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

const palette = ["#1e8ea0", "#ff7a45", "#0d5d56", "#e2a03f", "#33658a"];

type ChartPanelProps = {
  chart: Record<string, unknown>;
  rows: Record<string, unknown>[];
};

export function ChartPanel({ chart, rows }: ChartPanelProps) {
  if (!rows.length || chart.type === "table") {
    return <div className="rounded-[28px] border border-dashed border-ink/20 bg-mist p-8 text-sm text-ink/60">A chart will appear when the query returns a numeric series.</div>;
  }

  const chartType = String(chart.type ?? "bar");
  const xKey = String(chart.xKey ?? "");
  const yKey = String(chart.yKey ?? chart.valueKey ?? "");

  return (
    <div className="rounded-[28px] border border-ink/10 bg-white p-5">
      <h3 className="mb-5 text-lg font-semibold text-ink">{String(chart.title ?? "Result chart")}</h3>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          {chartType === "line" ? (
            <LineChart data={rows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#d9e1e5" />
              <XAxis dataKey={xKey} />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey={yKey} stroke="#1e8ea0" strokeWidth={3} dot={false} />
            </LineChart>
          ) : chartType === "pie" ? (
            <PieChart>
              <Tooltip />
              <Pie data={rows} dataKey={yKey} nameKey={xKey} outerRadius={100}>
                {rows.map((_, index) => (
                  <Cell key={index} fill={palette[index % palette.length]} />
                ))}
              </Pie>
            </PieChart>
          ) : (
            <BarChart data={rows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#d9e1e5" />
              <XAxis dataKey={xKey} />
              <YAxis />
              <Tooltip />
              <Bar dataKey={yKey} fill="#ff7a45" radius={[10, 10, 0, 0]} />
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}
