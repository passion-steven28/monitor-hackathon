import type { ReactNode } from "react";
import {
  ActivityIcon,
  AlertTriangleIcon,
  BotIcon,
  LayoutGridIcon,
  SettingsIcon,
} from "lucide-react";

export type SidebarNavItem = {
  title: string;
  path?: string;
  icon?: ReactNode;
  isActive?: boolean;
  subItems?: SidebarNavItem[];
};

export type SidebarNavGroup = {
  label?: string;
  items: SidebarNavItem[];
};

export const navGroups: SidebarNavGroup[] = [
  {
    items: [
      {
        title: "Overview",
        path: "/",
        icon: <LayoutGridIcon />,
        isActive: true,
      },
    ],
  },
  {
    label: "Monitoring",
    items: [
      {
        title: "Incidents",
        path: "/incidents",
        icon: <AlertTriangleIcon />,
      },
      {
        title: "AI Suggestions",
        path: "/incidents",
        icon: <BotIcon />,
      },
    ],
  },
  {
    label: "External",
    items: [
      {
        title: "Grafana",
        path: "http://localhost:3000",
        icon: <ActivityIcon />,
      },
      {
        title: "Django Admin",
        path: "http://localhost:8000/admin/",
        icon: <SettingsIcon />,
      },
    ],
  },
];

export const footerNavLinks: SidebarNavItem[] = [
  {
    title: "Sample app tester",
    path: "http://localhost:5001/",
    icon: <ActivityIcon />,
  },
];

export const navLinks: SidebarNavItem[] = [
  ...navGroups.flatMap((group) =>
    group.items.flatMap((item) =>
      item.subItems?.length ? [item, ...item.subItems] : [item]
    )
  ),
  ...footerNavLinks,
];
