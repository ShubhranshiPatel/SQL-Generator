"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { listDashboards, listHistory, listSchema } from "@/lib/api";

export default function DashboardPage() {
  const [schema, setSchema] = useState<Array<Record<string, unknown>>>([]);
  const [history, setHistory] = useState<Array<Record<string, unknown>>>([]);
  const [dashboards, setDashboards] = useState<Array<Record<string, unknown>>>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([listSchema(), listHistory(), listDashboards()])
      .then(([schemaResponse, historyResponse, dashboardsResponse]) => {
        setSchema(schemaResponse.sources);
        setHistory(historyResponse);
        setDashboards(dashboardsResponse);
      })
      .catch((requestError) => {
        setError(requestError instanceof Error ? requestError.message : "Could not load dashboard data.");
      });
  }, []);

  const cards = [
    { label: "Connected Sources", value: schema.length },
    { label: "Saved Dashboards", value: dashboards.length },
    { label: "Query History", value: history.length }
  ];

  return (
    <AppShell
      title="Executive Dashboard"
      subtitle="Track source coverage, recent analysis activity, and the reusable dashboards your team can turn into scheduled reporting."
    >
      {error && <p className="mb-4 rounded-2xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

      <div className="grid gap-4 md:grid-cols-3">
        {cards.map((card) => (
          <div key={card.label} className="rounded-[28px] bg-[linear-gradient(135deg,_#ffffff,_#e9f5f6)] p-5 shadow-soft">
            <div className="text-sm text-ink/60">{card.label}</div>
            <div className="mt-3 text-4xl font-semibold">{card.value}</div>
          </div>
        ))}
      </div>

      <div className="mt-8 grid gap-6 xl:grid-cols-[1fr_0.9fr]">
        <section className="rounded-[28px] border border-ink/10 bg-white p-5">
          <h3 className="text-lg font-semibold">Connected Data Sources</h3>
          <div className="mt-4 space-y-4">
            {schema.length === 0 && <p className="text-sm text-ink/60">No data sources connected yet.</p>}
            {schema.map((source) => (
              <div key={String(source.id)} className="rounded-2xl bg-mist p-4">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <div className="font-semibold">{String(source.name)}</div>
                    <div className="text-sm text-ink/60">{String(source.source_type)}</div>
                  </div>
                  <div className="rounded-full bg-white px-3 py-1 text-xs text-ink/60">
                    {Array.isArray(source.table_names) ? source.table_names.length : 0} tables
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-[28px] border border-ink/10 bg-white p-5">
          <h3 className="text-lg font-semibold">Recent Query History</h3>
          <div className="mt-4 space-y-4">
            {history.slice(0, 5).map((item) => (
              <div key={String(item.id)} className="rounded-2xl bg-sand p-4">
                <div className="text-sm font-medium">{String(item.question)}</div>
                <div className="mt-2 text-xs uppercase tracking-[0.18em] text-ink/50">{String(item.status)}</div>
              </div>
            ))}
            {history.length === 0 && <p className="text-sm text-ink/60">Your query history will appear here after the first workspace run.</p>}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
