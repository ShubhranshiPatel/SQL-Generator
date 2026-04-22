"use client";

import { FormEvent, useState } from "react";
import { LoaderCircle, SendHorizonal, Sparkles } from "lucide-react";
import { runQuery, QueryResponse } from "@/lib/api";
import { ChartPanel } from "@/components/chart-panel";
import { DataTable } from "@/components/data-table";

type Message = {
  role: "user" | "assistant";
  content: string;
  payload?: QueryResponse;
};

const starterPrompts = [
  "Show top 10 customers by sales this month",
  "Which products had declining revenue in the last quarter?",
  "Give region-wise total profit for 2025",
  "Find repeat customers with more than 3 orders"
];

export function QueryChat() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) return;

    setLoading(true);
    setError("");
    setMessages((current) => [...current, { role: "user", content: trimmed }]);
    setQuestion("");

    try {
      const response = await runQuery(trimmed);
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: response.insights.join(" "),
          payload: response
        }
      ]);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Query failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[1.4fr_0.8fr]">
      <section className="rounded-[32px] border border-ink/10 bg-white p-5">
        <div className="mb-4 flex flex-wrap gap-3">
          {starterPrompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => setQuestion(prompt)}
              className="rounded-full border border-lagoon/20 bg-lagoon/5 px-4 py-2 text-sm text-lagoon transition hover:bg-lagoon hover:text-white"
            >
              {prompt}
            </button>
          ))}
        </div>

        <div className="space-y-4">
          {messages.length === 0 && (
            <div className="rounded-[28px] bg-[linear-gradient(135deg,_#10212b,_#1e8ea0)] p-6 text-white">
              <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs uppercase tracking-[0.22em]">
                <Sparkles size={14} />
                Ask in plain English
              </div>
              <p className="text-lg leading-relaxed text-white/90">
                The workspace translates business questions into SQL, validates the query, executes it, and turns the result into charts and insights.
              </p>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`rounded-[28px] p-5 ${
                message.role === "user" ? "bg-sand text-ink" : "border border-ink/10 bg-mist text-ink"
              }`}
            >
              <div className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-ink/50">
                {message.role === "user" ? "Business Question" : "AI Analyst"}
              </div>
              <p className="whitespace-pre-wrap text-sm leading-7">{message.content}</p>

              {message.payload && (
                <div className="mt-5 space-y-5">
                  <div className="rounded-[24px] bg-ink p-4 text-sm text-white">
                    <div className="mb-2 text-xs uppercase tracking-[0.2em] text-white/60">Generated SQL</div>
                    <pre className="overflow-x-auto whitespace-pre-wrap text-xs leading-6 text-white/90">{message.payload.sql}</pre>
                  </div>

                  <ChartPanel chart={message.payload.chart} rows={message.payload.rows} />
                  <DataTable columns={message.payload.columns} rows={message.payload.rows} />

                  <div className="rounded-[24px] border border-ink/10 bg-white p-4">
                    <div className="mb-3 text-xs uppercase tracking-[0.2em] text-ink/50">Explainability</div>
                    <pre className="overflow-x-auto whitespace-pre-wrap text-xs text-ink/75">
                      {JSON.stringify(message.payload.explanation, null, 2)}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="mt-6 rounded-[28px] border border-ink/10 bg-white p-4 shadow-soft">
          <label className="mb-3 block text-xs font-semibold uppercase tracking-[0.2em] text-ink/50">
            Ask a business question
          </label>
          <div className="flex flex-col gap-3 lg:flex-row">
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Example: Show top 5 products by profit in 2025"
              className="min-h-[120px] flex-1 rounded-[20px] border border-ink/10 bg-mist px-4 py-3 text-sm outline-none ring-0 transition focus:border-lagoon"
            />
            <button
              type="submit"
              disabled={loading}
              className="inline-flex min-w-44 items-center justify-center gap-2 rounded-[20px] bg-ember px-5 py-4 text-sm font-semibold text-white transition hover:bg-[#e4642e] disabled:cursor-not-allowed disabled:bg-ember/60"
            >
              {loading ? <LoaderCircle className="animate-spin" size={18} /> : <SendHorizonal size={18} />}
              {loading ? "Running..." : "Generate SQL"}
            </button>
          </div>
          {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
        </form>
      </section>

      <aside className="space-y-5">
        <div className="rounded-[32px] bg-white p-5 shadow-soft">
          <h3 className="text-lg font-semibold">What this workspace returns</h3>
          <ul className="mt-4 space-y-3 text-sm text-ink/70">
            <li>Schema-aware SQL grounded in your uploaded tables.</li>
            <li>Read-only execution with limits and hallucination checks.</li>
            <li>Charts, explainability, and plain-English insight summaries.</li>
          </ul>
        </div>

        <div className="rounded-[32px] bg-[linear-gradient(160deg,_#1e8ea0,_#0d5d56)] p-5 text-white shadow-soft">
          <h3 className="text-lg font-semibold">Private deployment mode</h3>
          <p className="mt-3 text-sm text-white/80">
            Switch the backend to Ollama by setting <code>LLM_PROVIDER=ollama</code> and pointing it to your preferred local model.
          </p>
        </div>
      </aside>
    </div>
  );
}
