import { cn } from "@/lib/utils";
import type { HealthCheck } from "@/types/incident";
import type { ComponentProps } from "react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ActivityIcon, BotIcon, DatabaseIcon, GitBranchIcon, MailIcon } from "lucide-react";

type SystemStatusProps = ComponentProps<typeof Card> & {
  health: HealthCheck;
};

function statusOk(value: string): boolean {
  return value === "ok";
}

export function SystemStatus({ health, className, ...props }: SystemStatusProps) {
  const rows = [
    {
      label: "Django API",
      ok: statusOk(health.django),
      detail: health.django,
      icon: <ActivityIcon />,
    },
    {
      label: "Loki",
      ok: statusOk(health.loki),
      detail: health.loki,
      icon: <DatabaseIcon />,
    },
    {
      label: `AI (${health.ai_provider})`,
      ok: health.gemini_configured || health.deepseek_configured,
      detail: health.gemini_configured
        ? "Gemini configured"
        : health.deepseek_configured
          ? "DeepSeek configured"
          : "Not configured",
      icon: <BotIcon />,
    },
    {
      label: "Email alerts (Resend)",
      ok: health.resend_configured,
      detail: health.resend_configured ? "Configured" : "Set RESEND_ALERT_EMAIL",
      icon: <MailIcon />,
    },
    {
      label: "GitHub PRs",
      ok: health.github_configured,
      detail: health.github_configured ? "Connected" : "Optional",
      icon: <GitBranchIcon />,
    },
  ];

  return (
    <Card className={cn("gap-0 shadow-none dark:ring-0", className)} {...props}>
      <CardHeader className="border-b">
        <CardTitle>System status</CardTitle>
        <CardDescription>Stack health from Django /api/health/</CardDescription>
      </CardHeader>
      <CardContent className="px-0">
        <ul className="flex flex-col divide-y divide-border">
          {rows.map((row) => (
            <li className="flex h-16 items-center gap-3 px-4" key={row.label}>
              <span className="flex size-10 shrink-0 items-center justify-center rounded-md bg-muted [&_svg]:size-4">
                {row.icon}
              </span>
              <div className="min-w-0 flex-1">
                <p className="font-medium text-sm">{row.label}</p>
                <p className="text-muted-foreground text-xs">{row.detail}</p>
              </div>
              <Badge variant={row.ok ? "secondary" : "outline"}>{row.ok ? "OK" : "Setup"}</Badge>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}
