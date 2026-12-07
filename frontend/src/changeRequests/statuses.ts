// Status labels and chip colours. Every status always shows its text label, so
// colour is never the only cue (WCAG 1.4.1). Each pair meets AA contrast:
// text on background is at least 5.7:1 (checked in tests/statuses.test.ts).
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

export const RISK_LABELS: Record<RiskLevel, string> = {
  low: "Low",
  high: "High",
};

/** "Low", "High" or "Not classified yet" (drafts). */
export function riskLabel(risk: RiskLevel | null): string {
  return risk ? RISK_LABELS[risk] : "Not classified yet";
}
