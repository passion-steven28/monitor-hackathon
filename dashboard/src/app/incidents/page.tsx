import { AppShell } from "@/components/app-shell";
import { IncidentsTable } from "@/components/incident-views";
import { getIncidents } from "@/lib/api";

export default async function IncidentsPage() {
  const incidents = await getIncidents();

  return (
    <AppShell>
      <IncidentsTable incidents={incidents} />
    </AppShell>
  );
}
