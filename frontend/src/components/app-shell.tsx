"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, Database, History, LayoutDashboard, Lock, ScrollText, Sparkles } from "lucide-react";
import { ReactNode } from "react";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/workspace", label: "Query Workspace", icon: Sparkles },
  { href: "/upload", label: "Upload Sources", icon: Database },
  { href: "/history", label: "Query History", icon: History },
  { href: "/admin-rules", label: "Business Rules", icon: ScrollText }
];

export function AppShell({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(255,122,69,0.15),_transparent_30%),linear-gradient(160deg,#f7efe5_0%,#f3f6f8_45%,#e7f4f6_100%)] text-ink">
      <div className="mx-auto flex max-w-7xl flex-col gap-6 px-4 py-6 lg:flex-row">
        <aside className="w-full rounded-[28px] border border-white/60 bg-white/75 p-5 shadow-soft backdrop-blur lg:w-80">
          <div className="mb-6 rounded-[24px] bg-ink p-5 text-white">
            <div className="mb-3 inline-flex rounded-full bg-white/10 px-3 py-1 text-xs uppercase tracking-[0.25em] text-white/80">
              Business Copilot
            </div>
            <h1 className="text-2xl font-semibold">Natural Language SQL Generator</h1>
            <p className="mt-2 text-sm text-white/75">
              Ask business questions, inspect generated SQL, and turn raw tables into dashboards.
            </p>
          </div>

          <nav className="space-y-2">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-3 rounded-2xl px-4 py-3 text-sm transition ${
                    isActive ? "bg-lagoon text-white shadow-lg" : "bg-mist text-ink hover:bg-sand"
                  }`}
                >
                  <Icon size={18} />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="mt-6 rounded-[24px] bg-sand p-4 text-sm text-ink/75">
            <div className="mb-2 flex items-center gap-2 font-medium text-ink">
              <Lock size={16} />
              Secure by default
            </div>
            <p>
              Read-only SQL guardrails, schema-aware generation, result limits, and explainable query traces are built in.
            </p>
          </div>
        </aside>

        <main className="flex-1 rounded-[32px] border border-white/60 bg-white/80 p-6 shadow-soft backdrop-blur">
          <div className="mb-8 flex flex-col gap-3 border-b border-ink/10 pb-6 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-lagoon/10 px-3 py-1 text-xs font-semibold uppercase tracking-[0.22em] text-lagoon">
                <BarChart3 size={14} />
                Analytics Workspace
              </div>
              <h2 className="text-3xl font-semibold">{title}</h2>
              <p className="mt-2 max-w-3xl text-sm text-ink/70">{subtitle}</p>
            </div>
          </div>
          {children}
        </main>
      </div>
    </div>
  );
}
