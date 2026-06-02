// AgenticTrust API Client

import type {
  AgentsResponse,
  PlatformStats,
  ActivitiesResponse,
  CategoriesResponse,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8420";

async function fetchApi<T>(path: string, params?: Record<string, string>): Promise<T> {
  const url = new URL(`${API_BASE}${path}`);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v) url.searchParams.set(k, v);
    });
  }
  const res = await fetch(url.toString());
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export async function getAgents(params?: {
  search?: string;
  category?: string;
  sort?: string;
}): Promise<AgentsResponse> {
  return fetchApi<AgentsResponse>("/api/agents", params as Record<string, string>);
}

export async function getStats(): Promise<PlatformStats> {
  return fetchApi<PlatformStats>("/api/stats");
}

export async function getActivities(limit?: number): Promise<ActivitiesResponse> {
  return fetchApi<ActivitiesResponse>("/api/activities", limit ? { limit: String(limit) } : undefined);
}

export async function getCategories(): Promise<CategoriesResponse> {
  return fetchApi<CategoriesResponse>("/api/categories");
}
