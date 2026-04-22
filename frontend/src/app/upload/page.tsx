"use client";

import { FormEvent, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { connectApi, connectDatabase, uploadFile } from "@/lib/api";

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [fileName, setFileName] = useState("");
  const [apiPayload, setApiPayload] = useState('{"records":[{"customer_name":"Asha Corp","amount":4200}]}');
  const [databaseUri, setDatabaseUri] = useState("sqlite:///database/sample.db");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function handleFileUpload(event: FormEvent) {
    event.preventDefault();
    if (!file) return;
    setError("");
    setMessage("");
    try {
      const response = await uploadFile(file, fileName || undefined);
      setMessage(`Uploaded ${String(response.name)} successfully.`);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Upload failed.");
    }
  }

  async function handleApiConnect(event: FormEvent) {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      const parsed = JSON.parse(apiPayload);
      const response = await connectApi({
        name: "sample_api_source",
        records_path: "records",
        sample_payload: parsed
      });
      setMessage(`API source ${String(response.name)} connected.`);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "API connection failed.");
    }
  }

  async function handleDatabaseConnect(event: FormEvent) {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      const response = await connectDatabase({
        name: "warehouse_import",
        connection_uri: databaseUri
      });
      setMessage(`Database source ${String(response.name)} imported.`);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Database connection failed.");
    }
  }

  return (
    <AppShell
      title="Source Connections"
      subtitle="Bring business data into the analytics warehouse from spreadsheets, APIs, or SQL databases. Every source is profiled automatically for schema-aware retrieval."
    >
      {(message || error) && (
        <p className={`mb-4 rounded-2xl px-4 py-3 text-sm ${error ? "bg-red-50 text-red-700" : "bg-emerald-50 text-emerald-700"}`}>
          {error || message}
        </p>
      )}

      <div className="grid gap-6 xl:grid-cols-3">
        <form onSubmit={handleFileUpload} className="rounded-[28px] border border-ink/10 bg-white p-5">
          <h3 className="text-lg font-semibold">Upload Excel or CSV</h3>
          <p className="mt-2 text-sm text-ink/65">Files are normalized into queryable SQL tables with inferred metadata and sample rows.</p>
          <div className="mt-5 space-y-4">
            <input
              value={fileName}
              onChange={(event) => setFileName(event.target.value)}
              placeholder="Optional datasource name"
              className="w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
            />
            <input
              type="file"
              accept=".csv,.xls,.xlsx"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              className="w-full rounded-2xl border border-dashed border-ink/15 bg-mist px-4 py-3"
            />
            <button className="w-full rounded-2xl bg-ember px-4 py-3 text-sm font-semibold text-white">Upload file</button>
          </div>
        </form>

        <form onSubmit={handleApiConnect} className="rounded-[28px] border border-ink/10 bg-white p-5">
          <h3 className="text-lg font-semibold">Connect REST API</h3>
          <p className="mt-2 text-sm text-ink/65">Paste a sample JSON payload or switch to a live URL in the backend API connector.</p>
          <div className="mt-5 space-y-4">
            <textarea
              value={apiPayload}
              onChange={(event) => setApiPayload(event.target.value)}
              className="min-h-[220px] w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
            />
            <button className="w-full rounded-2xl bg-lagoon px-4 py-3 text-sm font-semibold text-white">Ingest API sample</button>
          </div>
        </form>

        <form onSubmit={handleDatabaseConnect} className="rounded-[28px] border border-ink/10 bg-white p-5">
          <h3 className="text-lg font-semibold">Connect SQL Database</h3>
          <p className="mt-2 text-sm text-ink/65">Import tables from SQLite, PostgreSQL, or MySQL with SQLAlchemy connection strings.</p>
          <div className="mt-5 space-y-4">
            <input
              value={databaseUri}
              onChange={(event) => setDatabaseUri(event.target.value)}
              className="w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
              placeholder="sqlite:///database/app.db"
            />
            <button className="w-full rounded-2xl bg-pine px-4 py-3 text-sm font-semibold text-white">Connect database</button>
          </div>
        </form>
      </div>
    </AppShell>
  );
}
