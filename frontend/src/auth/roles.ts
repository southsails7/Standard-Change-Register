// Display helpers for roles and users.
import type { Role } from "../api/auth";

/** Role names as shown in the app bar chip (matching the wireframes). */
export const ROLE_LABELS: Record<Role, string> = {
  engineer: "Engineer",
  reviewer: "Security Reviewer",
  admin: "Admin",
};

/** Roles that can raise change requests (engineers and reviewers, D32). */
export const CAN_RAISE: Role[] = ["engineer", "reviewer"];

/** Initials for the avatar: "Alice W" → "AW". */
export function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .slice(0, 2)
    .join("");
}
