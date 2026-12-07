// Status labels and chip colours, for light and dark mode. Every status always
// shows its text label, so colour is never the only cue (WCAG 1.4.1). Each
// pair meets AA contrast (checked in tests/statuses.test.tsx).
import type { PaletteMode } from "@mui/material/styles";

import type { ChangeStatus, RiskLevel } from "../api/changeRequests";

export interface StatusStyle {
  label: string;
  background: string;
  text: string;
}

export const STATUS_STYLES: Record<ChangeStatus, StatusStyle> = {
  draft: { label: "Draft", background: "#eeeeee", text: "#424242" },
  submitted: { label: "Submitted", background: "#e3f2fd", text: "#0d47a1" },
  auto_approved: { label: "Auto-approved", background: "#e8f5e9", text: "#1b5e20" },
  pending_review: { label: "Pending review", background: "#fff3e0", text: "#8a3a00" },
  approved: { label: "Approved", background: "#e0f2f1", text: "#004d40" },
  rejected: { label: "Rejected", background: "#ffebee", text: "#b71c1c" },
  implemented: { label: "Implemented", background: "#ede7f6", text: "#4527a0" },
};

/** Dark mode: tinted dark backgrounds with light text. */
export const STATUS_COLOURS_DARK: Record<ChangeStatus, Omit<StatusStyle, "label">> = {
  draft: { background: "#2e2e2e", text: "#e0e0e0" },
  submitted: { background: "#0d2a4a", text: "#90caf9" },
  auto_approved: { background: "#10301a", text: "#a5d6a7" },
  pending_review: { background: "#3a2400", text: "#ffcc80" },
  approved: { background: "#00332c", text: "#80cbc4" },
  rejected: { background: "#3d0e0e", text: "#ef9a9a" },
  implemented: { background: "#2a1a4a", text: "#c5b3f0" },
};

/** The label and colours of a status in the given mode. */
export function statusStyle(status: ChangeStatus, mode: PaletteMode): StatusStyle {
  const light = STATUS_STYLES[status];
  return mode === "dark" ? { label: light.label, ...STATUS_COLOURS_DARK[status] } : light;
}

export const RISK_LABELS: Record<RiskLevel, string> = {
  low: "Low",
  high: "High",
};

/** "Low", "High" or "Not classified yet" (drafts). */
export function riskLabel(risk: RiskLevel | null): string {
  return risk ? RISK_LABELS[risk] : "Not classified yet";
}
