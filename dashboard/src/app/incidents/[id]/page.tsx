import { notFound } from "next/navigation";
import { AppShell } from "@/components/app-shell";
import { IncidentDetailView } from "@/components/incident-views";
import { getIncident } from "@/lib/api";

type IncidentPageProps = {
  params: Promise<{ id: string }>;
};

export default async function IncidentDetailPage({ params }: IncidentPageProps) {
  const { id } = await params;
  const incidentId = Number(id);

  if (!Number.isFinite(incidentId)) {
    notFound();
  }

  try {
    const incident = await getIncident(incidentId);
    return (
      <AppShell>
        <IncidentDetailView incident={incident} />
      </AppShell>
    );
  } catch {
    notFound();
  }
}
