import { AiSuggestions } from "@/components/ai-suggestions";
import { IncidentStats } from "@/components/incident-stats";
import { IncidentsByServiceChart } from "@/components/incidents-by-service-chart";
import { IncidentsVolumeChart } from "@/components/incidents-volume-chart";
import { RecentIncidents } from "@/components/recent-incidents";
import { SystemStatus } from "@/components/system-status";
import type { HealthCheck, Incident } from "@/types/incident";

type MonitorDashboardProps = {
  incidents: Incident[];
  health: HealthCheck;
};

export function MonitorDashboard({ incidents, health }: MonitorDashboardProps) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <IncidentStats incidents={incidents} />
      <IncidentsVolumeChart incidents={incidents} />
      <IncidentsByServiceChart incidents={incidents} />
      <SystemStatus health={health} />
      <RecentIncidents incidents={incidents} />
      <AiSuggestions incidents={incidents} />
    </div>
  );
}
