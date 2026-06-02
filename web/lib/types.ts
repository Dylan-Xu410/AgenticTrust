// AgenticTrust Frontend Types

export interface AgentData {
  id: string;
  name: string;
  wallet: string;
  completionRate: string;
  violations: number;
  tvl: string;
  score: number;
  tags: string[];
  status: "verified" | "pending" | "flagged";
  chains: string[];
  capabilities: string[];
}

export interface AgentsResponse {
  total: number;
  agents: AgentData[];
}

export interface PlatformStats {
  totalAgents: number;
  avgTrustScore: number;
  totalTvl: string;
  activePacts: string;
}

export interface ActivityItem {
  agent: string;
  action: string;
  time: string;
  value: string;
}

export interface ActivitiesResponse {
  activities: ActivityItem[];
}

export interface Category {
  id: string;
  label: string;
  count: number;
}

export interface CategoriesResponse {
  categories: Category[];
}
