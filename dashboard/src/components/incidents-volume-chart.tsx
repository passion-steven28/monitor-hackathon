"use client";

import { cn } from "@/lib/utils";
import { groupIncidentsByDay } from "@/lib/incidents";
import type { Incident } from "@/types/incident";
import type { ComponentProps } from "react";
import { Area, AreaChart, CartesianGrid, XAxis, YAxis } from "recharts";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  type ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from "@/components/ui/chart";

const chartConfig = {
  count: {
    label: "Incidents",
    color: "var(--chart-1)",
  },
} satisfies ChartConfig;

type IncidentsVolumeChartProps = ComponentProps<typeof Card> & {
  incidents: Incident[];
};

export function IncidentsVolumeChart({ incidents, className, ...props }: IncidentsVolumeChartProps) {
  const chartData = groupIncidentsByDay(incidents);

  return (
    <Card className={cn("shadow-none md:col-span-2 dark:ring-0", className)} {...props}>
      <CardHeader>
        <CardTitle>Incident volume</CardTitle>
        <CardDescription>Errors detected over time</CardDescription>
      </CardHeader>
      <CardContent>
        <ChartContainer className="aspect-auto h-[220px] w-full" config={chartConfig}>
          <AreaChart data={chartData} margin={{ left: 0, right: 0, top: 8, bottom: 0 }}>
            <CartesianGrid vertical={false} />
            <XAxis
              axisLine={false}
              dataKey="date"
              tickFormatter={(value: string) => value.slice(5)}
              tickLine={false}
              tickMargin={8}
            />
            <YAxis allowDecimals={false} axisLine={false} tickLine={false} width={24} />
            <ChartTooltip content={<ChartTooltipContent />} />
            <Area
              dataKey="count"
              fill="var(--color-count)"
              fillOpacity={0.25}
              stroke="var(--color-count)"
              type="monotone"
            />
          </AreaChart>
        </ChartContainer>
      </CardContent>
    </Card>
  );
}
