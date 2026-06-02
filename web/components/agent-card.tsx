"use client"

import { useState } from "react"
import { cn } from "@/lib/utils"
import { Copy, Check, Shield, AlertTriangle, Lock } from "lucide-react"

interface AgentCardProps {
  name: string
  wallet: string
  completionRate: string
  violations: number
  tvl: string
  score: number
  tags: string[]
  status: "verified" | "pending" | "flagged"
}

export function AgentCard({
  name,
  wallet,
  completionRate,
  violations,
  tvl,
  score,
  tags,
  status,
}: AgentCardProps) {
  const [copied, setCopied] = useState(false)

  const copyWallet = (e: React.MouseEvent) => {
    e.stopPropagation()
    navigator.clipboard.writeText(wallet)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const truncatedWallet = `${wallet.slice(0, 6)}...${wallet.slice(-4)}`

  const getScoreColor = (score: number) => {
    if (score >= 95) return "text-primary"
    if (score >= 80) return "text-accent"
    return "text-yellow-500"
  }

  const getStatusIcon = () => {
    switch (status) {
      case "verified":
        return <Shield className="h-3.5 w-3.5 shrink-0 text-primary" />
      case "flagged":
        return <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-yellow-500" />
      default:
        return <Lock className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
    }
  }

  return (
    <div className="group relative overflow-hidden rounded-xl border border-zinc-800 bg-card p-4 transition-all duration-300 hover:border-zinc-700 hover:shadow-lg hover:shadow-primary/5">
      {/* Glow effect on hover */}
      <div className="pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-300 group-hover:opacity-100">
        <div className="absolute -inset-px rounded-xl bg-gradient-to-r from-primary/10 via-transparent to-accent/10" />
      </div>

      <div className="relative space-y-3">
        {/* Header */}
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0 flex-1 space-y-1">
            <div className="flex items-center gap-1.5">
              <h3 className="truncate text-sm font-semibold text-foreground">{name}</h3>
              {getStatusIcon()}
            </div>
            <button
              onClick={copyWallet}
              className="flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
            >
              <span className="font-mono">{truncatedWallet}</span>
              {copied ? (
                <Check className="h-3 w-3 shrink-0 text-primary" />
              ) : (
                <Copy className="h-3 w-3 shrink-0" />
              )}
            </button>
          </div>

          {/* ATS Score Badge */}
          <div className="flex shrink-0 flex-col items-end">
            <span className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
              ATS
            </span>
            <span
              className={cn(
                "font-mono text-2xl font-bold leading-none tracking-tight",
                getScoreColor(score)
              )}
              style={{
                textShadow: score >= 95 ? "0 0 20px rgba(163, 230, 53, 0.5)" : "none",
              }}
            >
              {score.toFixed(1)}
            </span>
          </div>
        </div>

        {/* Tags */}
        <div className="flex flex-wrap gap-1.5">
          {tags.map((tag) => (
            <span
              key={tag}
              className="rounded border border-zinc-800 bg-zinc-900/50 px-2 py-0.5 font-mono text-[10px] text-muted-foreground"
            >
              {tag}
            </span>
          ))}
        </div>

        {/* Metrics Grid */}
        <div className="grid grid-cols-3 gap-2 rounded-lg border border-zinc-800 bg-zinc-900/30 p-3">
          <div className="min-w-0">
            <p className="truncate text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
              Pact Completion
            </p>
            <p className="font-mono text-sm font-semibold text-primary">
              {completionRate}
            </p>
          </div>
          <div className="min-w-0">
            <p className="truncate text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
              Violations
            </p>
            <p
              className={cn(
                "font-mono text-sm font-semibold",
                violations === 0 ? "text-primary" : "text-destructive"
              )}
            >
              {violations}
            </p>
          </div>
          <div className="min-w-0">
            <p className="truncate text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
              Total TVL
            </p>
            <p className="truncate font-mono text-sm font-semibold text-accent">{tvl}</p>
          </div>
        </div>
      </div>
    </div>
  )
}
