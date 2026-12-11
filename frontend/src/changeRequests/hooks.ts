import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { listProducts, listStandardChanges } from "../api/catalogue";
import {
  createChangeRequest,
  getChangeRequest,
  getDashboardCounts,
  implementChangeRequest,
  listChangeRequests,
  submitChangeRequest,
  updateChangeRequest,
  NO_FILTERS,
  type ChangeRequestDetail,
  type ChangeRequestFilters,
  type ChangeRequestInput,
} from "../api/changeRequests";

/** Cache keys, so every list and detail can be refreshed after a change. */
export const changeRequestKeys = {
  all: ["change-requests"] as const,
  list: (page: number, pageSize: number, filters: ChangeRequestFilters) =>
    ["change-requests", "list", page, pageSize, filters] as const,
  counts: ["change-requests", "counts"] as const,
  detail: (id: number) => ["change-requests", "detail", id] as const,
};

export function useChangeRequests(
  page: number,
  pageSize: number,
  filters: ChangeRequestFilters = NO_FILTERS,
) {
  return useQuery({
    queryKey: changeRequestKeys.list(page, pageSize, filters),
    queryFn: () => listChangeRequests(page, pageSize, filters),
    placeholderData: keepPreviousData, // keep the table steady while paging
  });
}

export function useDashboardCounts() {
  return useQuery({ queryKey: changeRequestKeys.counts, queryFn: getDashboardCounts });
}

export function useChangeRequest(id: number) {
  return useQuery({
    queryKey: changeRequestKeys.detail(id),
    queryFn: () => getChangeRequest(id),
  });
}

export const catalogueKeys = {
  products: ["products"] as const,
  standardChanges: ["standard-changes"] as const,
};

export function useProducts() {
  return useQuery({ queryKey: catalogueKeys.products, queryFn: listProducts });
}

export function useStandardChanges() {
  return useQuery({
    queryKey: catalogueKeys.standardChanges,
    queryFn: listStandardChanges,
  });
}

/** After any change: store the new detail and refetch the lists and counts. */
function useStoreResult() {
  const queryClient = useQueryClient();
  return (detail: ChangeRequestDetail) => {
    queryClient.setQueryData(changeRequestKeys.detail(detail.id), detail);
    void queryClient.invalidateQueries({ queryKey: [...changeRequestKeys.all, "list"] });
    void queryClient.invalidateQueries({ queryKey: changeRequestKeys.counts });
  };
}

export function useCreateChangeRequest() {
  const store = useStoreResult();
  return useMutation({
    mutationFn: (body: ChangeRequestInput) => createChangeRequest(body),
    onSuccess: store,
  });
}

export function useUpdateChangeRequest(id: number) {
  const store = useStoreResult();
  return useMutation({
    mutationFn: (body: Partial<ChangeRequestInput>) => updateChangeRequest(id, body),
    onSuccess: store,
  });
}

export function useSubmitChangeRequest() {
  const store = useStoreResult();
  return useMutation({
    mutationFn: (id: number) => submitChangeRequest(id),
    onSuccess: store,
  });
}

export function useImplementChangeRequest() {
  const store = useStoreResult();
  return useMutation({
    mutationFn: (id: number) => implementChangeRequest(id),
    onSuccess: store,
  });
}
