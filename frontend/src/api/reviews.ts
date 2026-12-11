import type { ChangeRequest, ChangeRequestDetail } from "./changeRequests";
import { apiGet, apiPost, queryString, type Page } from "./client";

export type Decision = "approved" | "rejected";

/** A request waiting for review. `can_review` is false for your own requests. */
export interface QueueItem extends ChangeRequest {
  days_waiting: number;
  can_review: boolean;
}

export interface DecisionInput {
  decision: Decision;
  comment: string | null;
}

export function getReviewQueue(page: number, pageSize: number) {
  return apiGet<Page<QueueItem>>(
    `/api/reviews/queue?${queryString({ page, page_size: pageSize })}`,
  );
}

/** Approve or reject; returns the updated request with its reviews. */
export function decideChangeRequest(id: number, body: DecisionInput) {
  return apiPost<ChangeRequestDetail>(`/api/change-requests/${id}/reviews`, body);
}
