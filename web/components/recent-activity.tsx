"use client";

import { Clock, ExternalLink } from "lucide-react";
import type { ActivityItem } from "@/lib/types";

interface RecentActivityProps {
  activities: ActivityItem[];
}

export function RecentActivity({ activities }: RecentActivityProps) {
  return (
    <div className="min-w-0 space-y-3">
      <div className="flex items-center justify-between px-1">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Recent Activity
        </h2>
        <button className="flex shrink-0 items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-primary">
          <span>View all</span>
          <ExternalLink className="h-3 w-3" />
        </button>
      </div>
      <div className="space-y-2">
        {activities.length === 0 ? (
          <p className="px-1 text-xs text-muted-foreground">No recent activity</p>
        ) : (
          activities.map((activity, i) => (
            <div
              key={i}
              className="group flex min-w-0 items-center justify-between gap-2 overflow-hidden rounded-lg border border-zinc-800 bg-zinc-900/30 px-3 py-2.5 transition-colors hover:border-zinc-700"
            >
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-foreground">
                  {activity.agent}
                </p>
                <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  <Clock className="h-3 w-3 shrink-0" />
                  <span className="truncate">{activity.action}</span>
                  <span>•</span>
                  <span className="shrink-0">{activity.time}</span>
                </div>
              </div>
              <span className="shrink-0 font-mono text-xs text-primary">
                {activity.value}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
