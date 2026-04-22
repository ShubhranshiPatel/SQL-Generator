import Link from "next/link";

export default function HomePage() {
  return (
    <main className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(30,142,160,0.22),_transparent_30%),linear-gradient(180deg,_#10212b_0%,_#143847_35%,_#f7efe5_100%)] px-4 py-10 text-white">
      <div className="mx-auto max-w-6xl">
        <div className="rounded-[40px] border border-white/10 bg-white/8 p-8 backdrop-blur lg:p-12">
          <div className="mb-4 inline-flex rounded-full border border-white/15 px-4 py-2 text-xs uppercase tracking-[0.25em] text-white/80">
            SaaS-ready analytics copilot
          </div>
          <div className="grid gap-10 lg:grid-cols-[1.2fr_0.8fr]">
            <div>
              <h1 className="max-w-3xl text-5xl font-semibold leading-tight">
                Turn business questions into safe SQL, charts, and insights.
              </h1>
              <p className="mt-5 max-w-2xl text-lg leading-8 text-white/78">
                Upload spreadsheets, connect APIs or databases, define business rules, and let the app translate plain
                English into explainable analytics queries.
              </p>

              <div className="mt-8 flex flex-wrap gap-4">
                <Link href="/login" className="rounded-full bg-ember px-6 py-3 text-sm font-semibold text-white">
                  Open Workspace
                </Link>
                <Link href="/workspace" className="rounded-full border border-white/20 px-6 py-3 text-sm font-semibold text-white/90">
                  Explore Demo UI
                </Link>
              </div>
            </div>

            <div className="rounded-[32px] bg-white/10 p-6">
              <div className="mb-5 text-sm uppercase tracking-[0.22em] text-white/70">Core capabilities</div>
              <div className="space-y-4 text-sm leading-7 text-white/85">
                <p>Multi-source ingestion for CSV, Excel, APIs, and SQL databases.</p>
                <p>Schema retrieval with business aliases, inferred relationships, and sample rows.</p>
                <p>Read-only SQL guardrails with row limits, CTE-safe validation, and execution traces.</p>
                <p>Result tables, auto charts, dashboards, history, and admin-managed business formulas.</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
