// The navigation drawer's links for each role (only pages the role can use).
// "Decisions I have made" and "Users and roles" from the wireframes are out
// of scope (section 17, row 1).
import type { Role } from "../api/auth";

export interface NavItem {
  to: string;
  label: string;
}

const RAISE: NavItem = { to: "/requests/new", label: "Raise a change" };
const CATALOGUE: NavItem = { to: "/catalogue", label: "Standard change catalogue" };

export const NAV_ITEMS: Record<Role, NavItem[]> = {
  engineer: [{ to: "/requests", label: "My change requests" }, RAISE, CATALOGUE],
  reviewer: [
    { to: "/review", label: "Review queue" },
    { to: "/requests", label: "All change requests" },
    RAISE,
    CATALOGUE,
  ],
  admin: [
    { to: "/requests", label: "All change requests" },
    { to: "/admin/products", label: "Products" },
    { to: "/admin/catalogue", label: "Standard change catalogue" },
    { to: "/admin/audit", label: "Audit log" },
  ],
};
