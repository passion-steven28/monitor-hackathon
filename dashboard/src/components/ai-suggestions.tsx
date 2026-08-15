import Link from "next/link";
import { cn } from "@/lib/utils";
import { formatRelativeTime } from "@/lib/incidents";
import type { Incident } from "@/types/incident";
import type { ComponentProps } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ArrowRightIcon, BotIcon, GitPullRequestIcon, SparklesIcon } from "lucide-react";

type AiSuggestionsProps = ComponentProps<typeof Card> & {
  incidents: Incident[];
};

export function AiSuggestions({ incidents, className, ...props }: AiSuggestionsProps) {
  const items = incidents
    .filter((i) => i.pull_request?.explanation)
    .sort((a, b) => b.created_at.localeCompare(a.created_at))
    .slice(0, 5)
    .map((incident) => ({
      id: incident.id,
      title: incident.pull_request?.explanation ?? "",
      summary: incident.error_message,
      time: formatRelativeTime(incident.created_at),
      hasPr: incident.status === "pr_created",
    }));

  return (
    <Card className={cn("gap-0 shadow-none dark:ring-0", className)} {...props}>
      <CardHeader className="border-b">
        <CardTitle>AI suggestions</CardTitle>
        <CardDescription>Gemini-generated fix explanations</CardDescription>
      </CardHeader>
      <CardContent className="px-0">
        {items.length === 0 ? (
          <p className="px-4 py-8 text-center text-muted-foreground text-sm">
            No AI fixes yet. Add GEMINI_API_KEY and trigger a webhook.
          </p>
        ) : (
          <ul className="flex flex-col divide-y divide-border">
            {items.map((item) => (
              <li className="flex items-start gap-3 px-4 py-4" key={item.id}>
                <span
                  aria-hidden="true"
                  className="flex size-10 shrink-0 items-center justify-center rounded-md bg-muted [&_svg]:size-4"
                >
                  {item.hasPr ? <GitPullRequestIcon /> : <BotIcon />}
                </span>
                <div className="min-w-0 flex-1 space-y-1">
                  <Link className="line-clamp-2 text-pretty text-foreground text-xs leading-snug hover:underline" href={`/incidents/${item.id}`}>
                    {item.title}
                  </Link>
                  <p className="line-clamp-1 text-muted-foreground text-xs">{item.summary}</p>
                  <p className="text-muted-foreground text-xs tabular-nums">{item.time}</p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
      <div className="flex items-center justify-center border-t py-3">
        <Button nativeButton={false} render={<Link href="/incidents" />} size="sm" variant="ghost">
          View all
          <SparklesIcon aria-hidden="true" data-icon="inline-end" />
        </Button>
      </div>
    </Card>
  );
}
