// API calls for the health check.
import { apiGet } from "./client";

/** Response of GET /api/health. */
export interface HealthResponse {
  status: "ok" | "degraded";
  database: "ok" | "unreachable";
  version: string;
}

/** Fetches the application's health status. */
export function fetchHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>("/api/health");
}
