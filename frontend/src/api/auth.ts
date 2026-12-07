// API calls for signing in and out.
import { ApiError, apiGet, apiPost } from "./client";

export type Role = "engineer" | "reviewer" | "admin";

/** The signed-in user, as returned by /api/auth/me and /api/auth/login. */
export interface CurrentUser {
  id: number;
  name: string;
  email: string;
  role: Role;
}

export interface LoginRequest {
  email: string;
  password: string;
}

/** Returns the signed-in user, or null if nobody is signed in. */
export async function fetchCurrentUser(): Promise<CurrentUser | null> {
  try {
    return await apiGet<CurrentUser>("/api/auth/me");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return null;
    }
    throw error;
  }
}

/** Signs in; rejects with ApiError (401 wrong details, 429 locked, 422 invalid). */
export function login(body: LoginRequest): Promise<CurrentUser> {
  return apiPost<CurrentUser>("/api/auth/login", body);
}

/** Signs out the current user. */
export function logout(): Promise<{ message: string }> {
  return apiPost<{ message: string }>("/api/auth/logout");
}
