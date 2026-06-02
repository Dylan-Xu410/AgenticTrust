"use client";

import { Activity, Users, Shield, TrendingUp } from "lucide-react";
import type { PlatformStats } from "@/lib/types";

interface StatsOverviewProps {
  stats: PlatformStats | null;
  loading?: boolean;
}

const defaultStats: PlatformStats = {
  totalAgents: 0,
  avgTrustScore: 0,
  totalTvl: "$0",
  activePacts: "0",
};

export function StatsOverview({ stats, loading }: StatsOverviewProps) {
  const s = stats || defaultStats;

  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      <StatCard icon={Users} label="Total Agents" value={loading ? "..." : String(s.totalAgents)} />
      <StatCard icon={Shield} label="Avg Trust Score" value={loading ? "..." : String(s.avgTrustScore)} />
      <StatCard icon={TrendingUp} label="Total TVL" value={loading ? "..." : s.totalTvl} />
      <StatCard icon={Activity} label="Active Pacts" value={loading ? "..." : s.activePacts} />
    </div>
  );
}

function StatCard({ icon: Icon, label, value }: { icon: React.ComponentType<{ className?: string }>; label: string; value: string }) {
  return (
    <div className="min-w-0 overflow-hidden rounded-xl border border-zinc-800 bg-card p-3 sm:p-4 transition-colors hover:border-zinc-700">
      <Icon className="h-4 w-4 text-muted-foreground" />
      <div className="mt-2 sm:mt-3">
        <p className="truncate font-mono text-lg sm:text-2xl font-bold text-foreground">{value}</p>
        <p className="truncate text-[10px] sm:text-xs text-muted-foreground">{label}</p>
      </div>
    </div>
  );
}
