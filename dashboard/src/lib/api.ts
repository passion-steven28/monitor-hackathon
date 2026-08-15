import type { HealthCheck, Incident } from "@/types/incident";

const API_BASE =
  process.env.API_URL?.replace(/\/$/, "") ??
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ??
  "http://localhost:8000";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...init?.headers,
    },
    next: { revalidate: 0 },
  });

  if (!response.ok) {
    throw new Error(`API ${path} failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function getApiBase(): string {
  return API_BASE;
}

export async function getIncidents(): Promise<Incident[]> {
  return fetchJson<Incident[]>("/api/incidents/");
}

export async function getIncident(id: number): Promise<Incident> {
  return fetchJson<Incident>(`/api/incidents/${id}/`);
}

export async function getHealth(): Promise<HealthCheck> {
  return fetchJson<HealthCheck>("/api/health/");
}
