import { cn } from "@/lib/utils";
import {
  countByStatus,
  countWithAiFix,
  uniqueServices,
} from "@/lib/incidents";
import type { Incident } from "@/types/incident";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

type IncidentStatsProps = {
  incidents: Incident[];
};

export function IncidentStats({ incidents }: IncidentStatsProps) {
  const stats = [
    {
      label: "Total incidents",
      value: String(incidents.length),
      footnote: "All time",
    },
    {
      label: "Open / new",
      value: String(countByStatus(incidents, "new")),
      footnote: "Awaiting action",
    },
    {
      label: "PRs created",
      value: String(countByStatus(incidents, "pr_created")),
      footnote: "Auto-fix merged path",
    },
    {
      label: "AI suggestions",
      value: String(countWithAiFix(incidents)),
      footnote: `${uniqueServices(incidents).length} services`,
    },
  ];

  return (
    <>
      {stats.map((s) => (
        <Card className={cn("shadow-none dark:ring-0")} key={s.label}>
          <CardHeader>
            <CardTitle className="font-normal text-muted-foreground text-xs">
              {s.label}
            </CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            <p className="font-semibold text-2xl tabular-nums">{s.value}</p>
            <p className="text-muted-foreground text-xs">{s.footnote}</p>
          </CardContent>
        </Card>
      ))}
    </>
  );
}
