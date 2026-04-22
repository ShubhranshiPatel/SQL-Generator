"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { login, register } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const payload =
        mode === "login"
          ? await login(email, password)
          : await register(fullName, email, password);
      localStorage.setItem("nlsql_token", payload.access_token);
      localStorage.setItem("nlsql_user", JSON.stringify(payload.user));
      router.push("/dashboard");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[linear-gradient(135deg,_#10212b,_#1e8ea0,_#f7efe5)] px-4 py-12">
      <div className="grid w-full max-w-5xl gap-6 rounded-[36px] border border-white/15 bg-white/85 p-6 shadow-soft backdrop-blur lg:grid-cols-[1fr_0.85fr] lg:p-8">
        <section className="rounded-[30px] bg-ink p-8 text-white">
          <div className="mb-3 inline-flex rounded-full bg-white/10 px-3 py-1 text-xs uppercase tracking-[0.24em] text-white/70">
            Team analytics copilot
          </div>
          <h1 className="text-4xl font-semibold leading-tight">Natural Language SQL Generator</h1>
          <p className="mt-4 text-sm leading-7 text-white/75">
            This interface is designed for business teams who want answers fast without giving up SQL visibility, data governance, or safety.
          </p>

          <div className="mt-10 space-y-4 text-sm text-white/78">
            <p>Chat UI for natural language questions.</p>
            <p>Uploads, API connectors, and database imports into a local analytics warehouse.</p>
            <p>Role-based business rules and query history for repeatable reporting.</p>
          </div>
        </section>

        <section className="rounded-[30px] bg-white p-6">
          <div className="mb-6 flex gap-3">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`rounded-full px-4 py-2 text-sm ${mode === "login" ? "bg-lagoon text-white" : "bg-mist text-ink"}`}
            >
              Login
            </button>
            <button
              type="button"
              onClick={() => setMode("register")}
              className={`rounded-full px-4 py-2 text-sm ${mode === "register" ? "bg-lagoon text-white" : "bg-mist text-ink"}`}
            >
              Register
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <label className="block">
                <span className="mb-2 block text-sm font-medium">Full name</span>
                <input
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  className="w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
                  placeholder="Jordan Lee"
                />
              </label>
            )}

            <label className="block">
              <span className="mb-2 block text-sm font-medium">Email</span>
              <input
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                type="email"
                className="w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
                placeholder="you@company.com"
              />
            </label>

            <label className="block">
              <span className="mb-2 block text-sm font-medium">Password</span>
              <input
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                type="password"
                className="w-full rounded-2xl border border-ink/10 bg-mist px-4 py-3 outline-none focus:border-lagoon"
                placeholder="Minimum 8 characters"
              />
            </label>

            {error && <p className="text-sm text-red-600">{error}</p>}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-2xl bg-ember px-4 py-3 text-sm font-semibold text-white transition hover:bg-[#e4642e] disabled:bg-ember/60"
            >
              {loading ? "Please wait..." : mode === "login" ? "Login" : "Create account"}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
