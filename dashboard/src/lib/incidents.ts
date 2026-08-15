import type { Incident, IncidentStatus } from "@/types/incident";

export function countByStatus(incidents: Incident[], status: IncidentStatus): number {
  return incidents.filter((i) => i.status === status).length;
}

export function countWithAiFix(incidents: Incident[]): number {
  return incidents.filter((i) => i.pull_request?.explanation).length;
}

export function uniqueServices(incidents: Incident[]): string[] {
  return [...new Set(incidents.map((i) => i.service_name))];
}

export function formatRelativeTime(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  const minutes = Math.floor(diffMs / 60000);
  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

export function statusLabel(status: IncidentStatus): string {
  if (status === "new") return "New";
  if (status === "pr_created") return "PR Created";
  return "Ignored";
}

export function groupIncidentsByDay(incidents: Incident[]): { date: string; count: number }[] {
  const counts = new Map<string, number>();

  for (const incident of incidents) {
    const date = incident.created_at.slice(0, 10);
    counts.set(date, (counts.get(date) ?? 0) + 1);
  }

  return [...counts.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, count]) => ({ date, count }));
}

export function groupIncidentsByService(incidents: Incident[]): { service: string; count: number }[] {
  const counts = new Map<string, number>();

  for (const incident of incidents) {
    counts.set(incident.service_name, (counts.get(incident.service_name) ?? 0) + 1);
  }

  return [...counts.entries()].map(([service, count]) => ({ service, count }));
}
