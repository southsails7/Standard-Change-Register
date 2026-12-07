// Confirmation messages shown after each change request action (US10).
import type { ChangeRequestDetail } from "../api/changeRequests";

export function savedMessage(change: ChangeRequestDetail): string {
  return `${change.reference} was saved as a draft.`;
}

/** Tells the engineer what the classifier decided. */
export function submittedMessage(change: ChangeRequestDetail): string {
  if (change.status === "auto_approved") {
    return `${change.reference} matched ${change.standard_change?.code ?? "the catalogue"} and was auto-approved.`;
  }
  return `${change.reference} was sent to a security reviewer.`;
}

export function implementedMessage(change: ChangeRequestDetail): string {
  return `${change.reference} was marked as implemented.`;
}
