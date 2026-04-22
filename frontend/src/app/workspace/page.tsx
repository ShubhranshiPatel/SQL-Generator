import { AppShell } from "@/components/app-shell";
import { QueryChat } from "@/components/query-chat";

export default function WorkspacePage() {
  return (
    <AppShell
      title="Query Workspace"
      subtitle="Ask business questions in plain English and inspect the generated SQL, execution results, chart suggestions, and reasoning trace in one place."
    >
      <QueryChat />
    </AppShell>
  );
}
