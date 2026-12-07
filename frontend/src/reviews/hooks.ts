// TanStack Query hooks for the review queue and decisions.
import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import type { ChangeRequestDetail } from "../api/changeRequests";
import { decideChangeRequest, getReviewQueue, type DecisionInput } from "../api/reviews";
import { changeRequestKeys } from "../changeRequests/hooks";

export const reviewQueueKey = ["review-queue"] as const;

export function useReviewQueue(page: number, pageSize: number) {
  return useQuery({
    queryKey: [...reviewQueueKey, page, pageSize],
    queryFn: () => getReviewQueue(page, pageSize),
    placeholderData: keepPreviousData,
  });
}

/** Records a decision, then refreshes the queue, the lists and the detail. */
export function useDecideChangeRequest(id: number) {
  const queryClient = useQueryClient();
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: reviewQueueKey });
    void queryClient.invalidateQueries({ queryKey: changeRequestKeys.all });
  };
  return useMutation({
    mutationFn: (body: DecisionInput) => decideChangeRequest(id, body),
    onSuccess: (detail: ChangeRequestDetail) => {
      queryClient.setQueryData(changeRequestKeys.detail(id), detail);
      refresh();
    },
    // A 409 means someone else decided first: show the latest queue.
    onError: refresh,
  });
}
