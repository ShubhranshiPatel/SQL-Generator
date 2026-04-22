export const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000/api";

export type QueryResponse = {
  history_id: string;
  sql: string;
  columns: string[];
  rows: Record<string, unknown>[];
  explanation: Record<string, unknown>;
  chart: Record<string, unknown>;
  insights: string[];
};

function getToken() {
  if (typeof window === "undefined") {
    return "";
  }
  return localStorage.getItem("nlsql_token") ?? "";
}

async function parseResponse<T>(response: Response): Promise<T> {
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = payload.detail || payload.message || "Request failed";
    throw new Error(message);
  }
  return payload as T;
}

export async function request<T>(path: string, init: RequestInit = {}, isFormData = false): Promise<T> {
  const headers = new Headers(init.headers);
  if (!isFormData) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    cache: "no-store"
  });
  return parseResponse<T>(response);
}

export async function login(email: string, password: string) {
  return request<{ access_token: string; user: Record<string, unknown> }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password })
  });
}

export async function register(fullName: string, email: string, password: string) {
  return request<{ access_token: string; user: Record<string, unknown> }>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ full_name: fullName, email, password })
  });
}

export async function listSchema() {
  return request<{ sources: Array<Record<string, unknown>>; relationships: Array<Record<string, unknown>> }>("/schema");
}

export async function listHistory() {
  return request<Array<Record<string, unknown>>>("/history");
}

export async function listRules() {
  return request<Array<Record<string, unknown>>>("/rules");
}

export async function createRule(payload: Record<string, unknown>) {
  return request<Record<string, unknown>>("/rules", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function runQuery(question: string, dataSourceIds: string[] = []) {
  return request<QueryResponse>("/query", {
    method: "POST",
    body: JSON.stringify({ question, data_source_ids: dataSourceIds, max_rows: 25 })
  });
}

export async function uploadFile(file: File, name?: string, description?: string) {
  const formData = new FormData();
  formData.append("file", file);
  if (name) {
    formData.append("name", name);
  }
  if (description) {
    formData.append("description", description);
  }
  return request<Record<string, unknown>>("/upload", {
    method: "POST",
    body: formData
  }, true);
}

export async function connectApi(payload: Record<string, unknown>) {
  return request<Record<string, unknown>>("/connect-api", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function connectDatabase(payload: Record<string, unknown>) {
  return request<Record<string, unknown>>("/connect-database", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function createDashboard(payload: Record<string, unknown>) {
  return request<Record<string, unknown>>("/dashboards", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function listDashboards() {
  return request<Array<Record<string, unknown>>>("/dashboards");
}
