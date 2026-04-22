"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { listHistory } from "@/lib/api";

export default function HistoryPage() {
  const [history, setHistory] = useState<Array<Record<string, unknown>>>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    listHistory()
      .then(setHistory)
      .catch((requestError) => {
        setError(requestError instanceof Error ? requestError.message : "Could not load history.");
      });
  }, []);

  return (
    <AppShell
      title="Query History"
      subtitle="Review previous questions, generated SQL, and result previews so analysts can reuse work and turn ad hoc insights into repeatable dashboards."
    >
      {error && <p className="mb-4 rounded-2xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
      <div className="space-y-5">
        {history.map((item) => (
          <article key={String(item.id)} className="rounded-[28px] border border-ink/10 bg-white p-5">
            <div className="mb-2 text-xs uppercase tracking-[0.2em] text-ink/45">{String(item.created_at)}</div>
            <h3 className="text-lg font-semibold">{String(item.question)}</h3>
            <pre className="mt-4 overflow-x-auto rounded-2xl bg-ink p-4 text-xs text-white/90">{String(item.generated_sql)}</pre>
          </article>
        ))}
        {history.length === 0 && <p className="rounded-[28px] bg-white p-6 text-sm text-ink/60">Run a query in the workspace to populate history.</p>}
      </div>
    </AppShell>
  );
}
