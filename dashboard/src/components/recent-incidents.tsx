import Link from "next/link";
import { cn } from "@/lib/utils";
import { formatRelativeTime, statusLabel } from "@/lib/incidents";
import type { Incident, IncidentStatus } from "@/types/incident";
import type { ComponentProps } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ArrowRightIcon, ServerIcon } from "lucide-react";

function statusVariant(
  status: IncidentStatus
): ComponentProps<typeof Badge>["variant"] {
  if (status === "new") return "destructive";
  if (status === "pr_created") return "default";
  return "outline";
}

type RecentIncidentsProps = ComponentProps<typeof Card> & {
  incidents: Incident[];
};

export function RecentIncidents({ incidents, className, ...props }: RecentIncidentsProps) {
  const rows = [...incidents]
    .sort((a, b) => b.created_at.localeCompare(a.created_at))
    .slice(0, 8);

  return (
    <Card
      className={cn("gap-0 shadow-none md:col-span-2 dark:ring-0", className)}
      {...props}
    >
      <CardHeader className="border-b">
        <CardTitle>Recent incidents</CardTitle>
        <CardDescription>Errors detected from Grafana alerts and Loki logs</CardDescription>
      </CardHeader>
      <CardContent className="p-0">
        <Table>
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <TableHead className="pl-6">Service</TableHead>
              <TableHead className="hidden sm:table-cell">Error</TableHead>
              <TableHead className="min-w-48">AI suggestion</TableHead>
              <TableHead className="text-right">When</TableHead>
              <TableHead className="pr-6 text-right">Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.length === 0 ? (
              <TableRow>
                <TableCell className="py-8 text-center text-muted-foreground" colSpan={5}>
                  No incidents yet. Trigger an error at /error on the sample app.
                </TableCell>
              </TableRow>
            ) : (
              rows.map((incident) => (
                <TableRow className="h-14 hover:bg-transparent" key={incident.id}>
                  <TableCell className="max-w-36 truncate pl-6 font-medium">
                    <Link
                      className="inline-flex items-center gap-2 hover:underline"
                      href={`/incidents/${incident.id}`}
                    >
                      <ServerIcon />
                      {incident.service_name}
                    </Link>
                  </TableCell>
                  <TableCell className="hidden max-w-48 sm:table-cell">
                    <span className="line-clamp-1 text-muted-foreground text-sm">
                      {incident.error_message}
                    </span>
                  </TableCell>
                  <TableCell className="max-w-xs">
                    {incident.pull_request?.explanation ? (
                      <Link
                        className="line-clamp-2 text-muted-foreground text-sm hover:underline"
                        href={`/incidents/${incident.id}`}
                      >
                        {incident.pull_request.explanation}
                      </Link>
                    ) : (
                      <span className="text-muted-foreground text-sm">Pending</span>
                    )}
                  </TableCell>
                  <TableCell className="text-right text-muted-foreground text-sm">
                    {formatRelativeTime(incident.created_at)}
                  </TableCell>
                  <TableCell className="pr-6 text-right">
                    <Badge variant={statusVariant(incident.status)}>
                      {statusLabel(incident.status)}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
        <div className="flex justify-center border-t py-3">
          <Button nativeButton={false} render={<Link href="/incidents" />} size="sm" variant="ghost">
            View all incidents
            <ArrowRightIcon aria-hidden="true" data-icon="inline-end" />
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
