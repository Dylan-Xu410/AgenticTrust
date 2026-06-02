"use client";

import { cn } from "@/lib/utils";
import { Bot, Vault, Database, Cpu } from "lucide-react";
import type { Category } from "@/lib/types";

interface CategoryFiltersProps {
  categories: Category[];
  activeCategory: string;
  onSelect: (id: string) => void;
}

const iconMap: Record<string, React.ComponentType<{ className?: string }>> = {
  defi: Vault,
  scraper: Database,
  data: Database,
  api: Database,
  oracle: Cpu,
  llm: Cpu,
  swap: Bot,
  solana: Bot,
  nft: Bot,
  arbitrage: Bot,
  liquidity: Vault,
};

export function CategoryFilters({
  categories,
  activeCategory,
  onSelect,
}: CategoryFiltersProps) {
  return (
    <div className="space-y-2">
      <h2 className="px-3 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
        Categories
      </h2>
      <nav className="space-y-1">
        {categories.map((cat) => {
          const Icon = iconMap[cat.id] || Bot;
          const isActive = activeCategory === cat.id;
          return (
            <button
              key={cat.id}
              onClick={() => onSelect(cat.id)}
              className={cn(
                "group flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-200",
                isActive
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:bg-zinc-800/50 hover:text-foreground"
              )}
            >
              <div className="flex items-center gap-3">
                <Icon
                  className={cn(
                    "h-4 w-4 transition-colors",
                    isActive
                      ? "text-primary"
                      : "text-muted-foreground group-hover:text-foreground"
                  )}
                />
                <span>{cat.label}</span>
              </div>
              <span
                className={cn(
                  "font-mono text-xs",
                  isActive ? "text-primary" : "text-zinc-500"
                )}
              >
                {cat.count}
              </span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
