"use client";

import { Button } from "@/components/ui/button";
import { Wallet } from "lucide-react";

export function TopNav() {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-zinc-800 bg-background/80 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-4">
          <h1 className="text-lg font-bold tracking-tight text-foreground sm:text-xl">
            <span className="text-primary">AGENTIC</span>
            <span className="text-foreground">TRUST</span>
          </h1>
          <span className="hidden text-xs text-muted-foreground sm:block">
            The Reputation Infrastructure for Agentic Commerce
          </span>
        </div>
        <Button
          variant="outline"
          className="border-zinc-700 bg-transparent text-foreground hover:border-primary hover:bg-primary/10 hover:text-primary"
          onClick={() => window.open("https://www.cobo.com/agentic-wallet", "_blank")}
        >
          <Wallet className="mr-2 h-4 w-4" />
          <span className="hidden sm:inline">Connect Cobo Wallet</span>
          <span className="sm:hidden">Connect</span>
        </Button>
      </div>
    </header>
  );
}
