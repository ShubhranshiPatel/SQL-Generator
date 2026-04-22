"use client";

import { FormEvent, useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { createRule, listRules } from "@/lib/api";

export default function AdminRulesPage() {
  const [rules, setRules] = useState<Array<Record<string, unknown>>>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [expression, setExpression] = useState("");
  const [synonyms, setSynonyms] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadRules() {
    try {
      const response = await listRules();
      setRules(response);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not load rules.");
    }
  }

  useEffect(() => {
    loadRules();
  }, []);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      await createRule({
        name,
        description,
        sql_expression: expression,
        synonyms: synonyms
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean)
      });
      setMessage("Business rule created successfully.");
      setName("");
      setDescription("");
      setExpression("");
      setSynonyms("");
      await loadRules();
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Rule creation failed.");
    }
  }

  return (
    <AppShell
      title="Business Rules"
      subtitle="Define shared formulas like revenue, profit, active customer, or custom KPI logic so the query engine can apply business semantics consistently."
    >
      {(message || error) && (
        <p className={`mb-4 rounded-2xl px-4 py-3 text-sm ${error ? "bg-red-50 text-red-700" : "bg-emerald-50 text-emerald-700"}`}>
          {error || message}
        </p>
      )}

      <div className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
        <form onSubmit={handleSubmit} className="rounded-[28px] border border-ink/10 bg-white p-5">
          <h3 className="text-lg font-semibold">Create rule</h3>
          <div className="mt-5 space-y-4">
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="profit"
              className="w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
            />
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Profit is revenue minus cost"
              className="min-h-[100px] w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
            />
            <input
              value={expression}
              onChange={(event) => setExpression(event.target.value)}
              placeholder="(quantity * price) - cost"
              className="w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
            />
            <input
              value={synonyms}
              onChange={(event) => setSynonyms(event.target.value)}
              placeholder="margin, earnings"
              className="w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
            />
            <button className="w-full rounded-2xl bg-ember px-4 py-3 text-sm font-semibold text-white">Save business rule</button>
          </div>
        </form>

        <section className="rounded-[28px] border border-ink/10 bg-white p-5">
          <h3 className="text-lg font-semibold">Existing rules</h3>
          <div className="mt-5 space-y-4">
            {rules.map((rule) => (
              <div key={String(rule.id)} className="rounded-2xl bg-mist p-4">
                <div className="font-semibold">{String(rule.name)}</div>
                <p className="mt-2 text-sm text-ink/70">{String(rule.description)}</p>
                <pre className="mt-3 rounded-xl bg-ink p-3 text-xs text-white/85">{String(rule.sql_expression)}</pre>
              </div>
            ))}
            {rules.length === 0 && <p className="text-sm text-ink/60">No business rules defined yet.</p>}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
