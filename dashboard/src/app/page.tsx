import { AppShell } from "@/components/app-shell";
import { MonitorDashboard } from "@/components/monitor-dashboard";
import { getHealth, getIncidents } from "@/lib/api";

export default async function HomePage() {
  const [incidents, health] = await Promise.all([getIncidents(), getHealth()]);

  return (
    <AppShell>
      <MonitorDashboard health={health} incidents={incidents} />
    </AppShell>
  );
}
