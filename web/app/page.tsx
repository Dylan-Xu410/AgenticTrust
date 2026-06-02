"use client";

import { useEffect, useRef, useState } from "react";
import { TopNav } from "@/components/top-nav";
import { CategoryFilters } from "@/components/category-filters";
import { AgentCard } from "@/components/agent-card";
import { StatsOverview } from "@/components/stats-overview";
import { SearchBar } from "@/components/search-bar";
import { RecentActivity } from "@/components/recent-activity";
import { getAgents, getStats, getActivities, getCategories } from "@/lib/api";
import type {
  AgentData,
  PlatformStats,
  ActivityItem,
  Category,
} from "@/lib/types";

export default function Home() {
  const [agents, setAgents] = useState<AgentData[]>([]);
  const [totalAgents, setTotalAgents] = useState(0);
  const [stats, setStats] = useState<PlatformStats | null>(null);
  const [activities, setActivities] = useState<ActivityItem[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState("all");
  const [sortBy, setSortBy] = useState("score");
  const isInitialMount = useRef(true);

  // Initial data load — fetches everything once
  useEffect(() => {
    async function load() {
      try {
        const [agentsRes, statsRes, activitiesRes, categoriesRes] =
          await Promise.all([
            getAgents(),
            getStats(),
            getActivities(),
            getCategories(),
          ]);
        setAgents(agentsRes.agents);
        setTotalAgents(agentsRes.total);
        setStats(statsRes);
        setActivities(activitiesRes.activities);
        setCategories(categoriesRes.categories);
      } catch (err) {
        console.error("Failed to load data:", err);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  // Filtered data load — only fires when user changes filters (not on mount)
  useEffect(() => {
    if (isInitialMount.current) {
      isInitialMount.current = false;
      return;
    }

    async function loadFiltered() {
      setLoading(true);
      try {
        const res = await getAgents({
          search: search || undefined,
          category: activeCategory !== "all" ? activeCategory : undefined,
          sort: sortBy,
        });
        setAgents(res.agents);
        setTotalAgents(res.total);
      } catch (err) {
        console.error("Failed to filter agents:", err);
      } finally {
        setLoading(false);
      }
    }
    loadFiltered();
  }, [search, activeCategory, sortBy]);

  return (
    <div className="min-h-screen overflow-x-hidden bg-background">
      <TopNav />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        {/* Stats Overview */}
        <div className="mb-8">
          <StatsOverview stats={stats} loading={loading} />
        </div>

        {/* Main Content Grid */}
        <div className="grid gap-6 lg:grid-cols-[240px_minmax(0,1fr)_280px]">
          {/* Left Sidebar - Categories */}
          <aside className="hidden lg:block">
            <div className="sticky top-24">
              <CategoryFilters
                categories={categories}
                activeCategory={activeCategory}
                onSelect={setActiveCategory}
              />
            </div>
          </aside>

          {/* Center - Agent Feed */}
          <div className="min-w-0 space-y-4">
            <SearchBar onSearch={setSearch} />

            <div className="flex items-center justify-between">
              <h2 className="text-sm font-medium text-muted-foreground">
                显示{" "}
                <span className="text-foreground">{loading && agents.length === 0 ? "..." : totalAgents}</span>{" "}
                个注册代理
              </h2>
              <div className="flex items-center gap-2">
                <span className="text-xs text-muted-foreground">排序：</span>
                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value)}
                  className="rounded border border-zinc-800 bg-zinc-900/50 px-2 py-1 text-xs text-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary/20"
                >
                  <option value="score">信任评分</option>
                  <option value="tvl">TVL</option>
                </select>
              </div>
            </div>

            {loading && agents.length === 0 ? (
              <div className="grid gap-4 sm:grid-cols-2 [&>*]:min-w-0">
                {Array.from({ length: 4 }).map((_, i) => (
                  <div
                    key={i}
                    className="animate-pulse rounded-xl border border-zinc-800 bg-card p-4 h-48"
                  />
                ))}
              </div>
            ) : agents.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-20 text-muted-foreground">
                <p className="text-lg">No agents found</p>
                <p className="text-sm">Try adjusting your search or filters</p>
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 [&>*]:min-w-0">
                {agents.map((agent) => (
                  <AgentCard key={agent.id} {...agent} />
                ))}
              </div>
            )}
          </div>

          {/* Right Sidebar - Activity */}
          <aside className="hidden lg:block">
            <div className="sticky top-24">
              <RecentActivity activities={activities} />
            </div>
          </aside>
        </div>
      </main>

      {/* Mobile Bottom Navigation */}
      <div className="fixed bottom-0 left-0 right-0 border-t border-zinc-800 bg-background/95 backdrop-blur-sm lg:hidden">
        <div className="flex items-center justify-around py-2">
          {categories.slice(0, 5).map((cat) => (
            <button
              key={cat.id}
              onClick={() => setActiveCategory(cat.id)}
              className={`flex flex-col items-center gap-1 px-3 py-1 text-xs transition-colors ${
                activeCategory === cat.id
                  ? "text-primary"
                  : "text-muted-foreground hover:text-primary"
              }`}
            >
              <span>{cat.label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
