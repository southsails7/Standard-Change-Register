// Client-side rules for the decision form, mirroring the server's
// (business rule 6): a comment is required to reject, optional to approve,
// and 10–1000 characters when given.
import { z } from "zod";

import type { ChangeRequestDetail } from "../api/changeRequests";
import type { DecisionInput } from "../api/reviews";

export const COMMENT_MIN = 10;
export const COMMENT_MAX = 1000;

export const decisionSchema = z
  .object({
    decision: z.enum(["approved", "rejected", ""]),
    comment: z.string().trim(),
  })
  .superRefine(({ decision, comment }, context) => {
    if (decision === "") {
      context.addIssue({
        code: "custom",
        path: ["decision"],
        message: "Choose approve or reject",
      });
    }
    if (decision === "rejected" && comment === "") {
      context.addIssue({
        code: "custom",
        path: ["comment"],
        message: "Enter a comment explaining why you are rejecting it",
      });
    } else if (comment !== "" && comment.length < COMMENT_MIN) {
      context.addIssue({
        code: "custom",
        path: ["comment"],
        message: `Comment must be at least ${COMMENT_MIN} characters`,
      });
    } else if (comment.length > COMMENT_MAX) {
      context.addIssue({
        code: "custom",
        path: ["comment"],
        message: `Comment must be ${COMMENT_MAX} characters or fewer`,
      });
    }
  });

export type DecisionFormValues = z.infer<typeof decisionSchema>;
export type DecisionField = keyof DecisionFormValues;

/** Fields in page order with their input ids (for the error summary). */
export const DECISION_FIELD_IDS: Record<DecisionField, string> = {
  decision: "decision",
  comment: "comment",
};

export const EMPTY_DECISION: DecisionFormValues = { decision: "", comment: "" };

export function toDecisionInput(values: DecisionFormValues): DecisionInput {
  return {
    decision: values.decision === "rejected" ? "rejected" : "approved",
    comment: values.comment === "" ? null : values.comment,
  };
}

/** Confirmation shown after a decision (US10). */
export function decidedMessage(change: ChangeRequestDetail): string {
  if (change.status === "rejected") {
    return `${change.reference} was rejected. ${change.requester.name} can now edit and resubmit it.`;
  }
  return `${change.reference} was approved.`;
}
