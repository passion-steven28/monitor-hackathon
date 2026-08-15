import Link from "next/link";
import { cn } from "@/lib/utils";
import { formatRelativeTime, statusLabel } from "@/lib/incidents";
import type { Incident } from "@/types/incident";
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
import { ArrowLeftIcon, BotIcon, SparklesIcon } from "lucide-react";

type IncidentsTableProps = {
  incidents: Incident[];
};

export function IncidentsTable({ incidents }: IncidentsTableProps) {
  const rows = [...incidents].sort((a, b) => b.created_at.localeCompare(a.created_at));

  return (
    <Card className={cn("gap-0 shadow-none dark:ring-0")}>
      <CardHeader className="border-b">
        <CardTitle>All incidents</CardTitle>
        <CardDescription>{rows.length} total — AI suggestions shown when available</CardDescription>
      </CardHeader>
      <CardContent className="p-0">
        <Table>
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <TableHead className="pl-6">ID</TableHead>
              <TableHead>Service</TableHead>
              <TableHead>Error</TableHead>
              <TableHead className="min-w-64">AI suggestion</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="pr-6 text-right">Created</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((incident) => (
              <TableRow className="hover:bg-transparent" key={incident.id}>
                <TableCell className="pl-6">
                  <Link className="font-medium hover:underline" href={`/incidents/${incident.id}`}>
                    #{incident.id}
                  </Link>
                </TableCell>
                <TableCell>{incident.service_name}</TableCell>
                <TableCell className="max-w-xs truncate text-muted-foreground">
                  {incident.error_message}
                </TableCell>
                <TableCell className="max-w-sm">
                  {incident.pull_request?.explanation ? (
                    <Link
                      className="flex items-start gap-2 text-sm hover:underline"
                      href={`/incidents/${incident.id}`}
                    >
                      <BotIcon className="mt-0.5 shrink-0 text-primary" />
                      <span className="line-clamp-2 text-muted-foreground">
                        {incident.pull_request.explanation}
                      </span>
                    </Link>
                  ) : (
                    <span className="text-muted-foreground text-sm">Pending AI analysis</span>
                  )}
                </TableCell>
                <TableCell>
                  <Badge variant={incident.status === "new" ? "destructive" : "secondary"}>
                    {statusLabel(incident.status)}
                  </Badge>
                </TableCell>
                <TableCell className="pr-6 text-right text-muted-foreground text-sm">
                  {formatRelativeTime(incident.created_at)}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

function AiSuggestionPanel({ incident }: { incident: Incident }) {
  const suggestion = incident.pull_request?.explanation;

  return (
    <Card className="border-primary/20 bg-primary/5 shadow-none dark:ring-0">
      <CardHeader>
        <div className="flex items-center gap-2">
          <span className="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <SparklesIcon />
          </span>
          <div>
            <CardTitle>AI suggestion</CardTitle>
            <CardDescription>Gemini-generated fix analysis</CardDescription>
          </div>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {suggestion ? (
          <>
            <p className="text-sm leading-relaxed">{suggestion}</p>
            {incident.pull_request?.branch_name ? (
              <p className="text-muted-foreground text-xs">
                Suggested branch: <code className="rounded bg-muted px-1 py-0.5">{incident.pull_request.branch_name}</code>
              </p>
            ) : null}
            {incident.pull_request?.url.startsWith("http") &&
            !incident.pull_request.url.includes("localhost:8000") ? (
              <Button
                nativeButton={false}
                render={<a href={incident.pull_request.url} rel="noreferrer" target="_blank" />}
                size="sm"
              >
                Open pull request
              </Button>
            ) : null}
          </>
        ) : (
          <div className="flex flex-col gap-2">
            <p className="text-muted-foreground text-sm">
              No AI fix generated yet. Ensure <code>GEMINI_API_KEY</code> is set in Django, then
              re-trigger the Grafana webhook or hit the sample app error endpoint.
            </p>
            <Button
              nativeButton={false}
              render={<a href="http://localhost:5001/error" rel="noreferrer" target="_blank" />}
              size="sm"
              variant="outline"
            >
              Trigger demo error
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export function IncidentDetailView({ incident }: { incident: Incident }) {
  return (
    <div className="flex flex-col gap-4">
      <Button nativeButton={false} render={<Link href="/incidents" />} size="sm" variant="ghost">
        <ArrowLeftIcon data-icon="inline-start" />
        Back to incidents
      </Button>

      <AiSuggestionPanel incident={incident} />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="shadow-none lg:col-span-2 dark:ring-0">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle>Incident #{incident.id}</CardTitle>
              <Badge variant={incident.status === "new" ? "destructive" : "secondary"}>
                {statusLabel(incident.status)}
              </Badge>
            </div>
            <CardDescription>
              {incident.service_name} · {formatRelativeTime(incident.created_at)}
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <div>
              <p className="mb-1 font-medium text-sm">Error message</p>
              <p className="text-muted-foreground text-sm">{incident.error_message}</p>
            </div>
            {incident.stack_trace ? (
              <div>
                <p className="mb-1 font-medium text-sm">Stack trace</p>
                <pre className="overflow-x-auto rounded-md bg-muted p-3 font-mono text-xs">
                  {incident.stack_trace}
                </pre>
              </div>
            ) : null}
          </CardContent>
        </Card>

        <Card className="shadow-none dark:ring-0">
          <CardHeader>
            <CardTitle>Metadata</CardTitle>
            <CardDescription>Incident fingerprint and links</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3 text-sm">
            <div>
              <p className="text-muted-foreground text-xs">Fingerprint</p>
              <code className="text-xs">{incident.fingerprint}</code>
            </div>
            <div>
              <p className="text-muted-foreground text-xs">Service</p>
              <p>{incident.service_name}</p>
            </div>
            {incident.pull_request ? (
              <div>
                <p className="text-muted-foreground text-xs">Recorded at</p>
                <p>{formatRelativeTime(incident.pull_request.created_at)}</p>
              </div>
            ) : null}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
