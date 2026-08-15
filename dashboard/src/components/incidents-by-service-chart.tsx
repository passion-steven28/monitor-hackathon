"use client";

import { cn } from "@/lib/utils";
import { groupIncidentsByService } from "@/lib/incidents";
import type { Incident } from "@/types/incident";
import type { ComponentProps } from "react";
import { LabelList, Pie, PieChart } from "recharts";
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
  ChartLegend,
  ChartLegendContent,
} from "@/components/ui/chart";

const colors = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)", "var(--chart-5)"];

type IncidentsByServiceChartProps = ComponentProps<typeof Card> & {
  incidents: Incident[];
};

export function IncidentsByServiceChart({ incidents, className, ...props }: IncidentsByServiceChartProps) {
  const grouped = groupIncidentsByService(incidents);
  const chartData = grouped.map((row, index) => ({
    service: row.service,
    count: row.count,
    fill: colors[index % colors.length],
  }));

  const chartConfig = chartData.reduce<ChartConfig>(
    (acc, row) => {
      acc[row.service] = { label: row.service, color: row.fill };
      return acc;
    },
    { count: { label: "Incidents" } }
  );

  return (
    <Card className={cn("shadow-none dark:ring-0", className)} {...props}>
      <CardHeader>
        <CardTitle>By service</CardTitle>
        <CardDescription>Incident distribution</CardDescription>
      </CardHeader>
      <CardContent>
        {chartData.length === 0 ? (
          <p className="py-12 text-center text-muted-foreground text-sm">No data yet</p>
        ) : (
          <ChartContainer className="mx-auto aspect-square max-h-[220px]" config={chartConfig}>
            <PieChart>
              <Pie data={chartData} dataKey="count" innerRadius={50} nameKey="service" strokeWidth={2}>
                <LabelList
                  className="fill-background"
                  dataKey="service"
                  formatter={(value) => String(value).slice(0, 12)}
                  stroke="none"
                />
              </Pie>
              <ChartLegend content={<ChartLegendContent nameKey="service" />} />
            </PieChart>
          </ChartContainer>
        )}
      </CardContent>
    </Card>
  );
}
