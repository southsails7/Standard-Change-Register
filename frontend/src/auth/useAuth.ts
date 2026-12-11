import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  fetchCurrentUser,
  login,
  logout,
  type CurrentUser,
  type LoginRequest,
} from "../api/auth";
import { clearCsrfToken } from "../api/client";
import { clearAllDrafts } from "../utils/drafts";

/** Cache key for the signed-in user. Setting it to null signs the UI out. */
export const CURRENT_USER_KEY = ["auth", "me"] as const;

/** The signed-in user (`null` when signed out, `undefined` while loading). */
export function useCurrentUser() {
  return useQuery<CurrentUser | null>({
    queryKey: CURRENT_USER_KEY,
    queryFn: fetchCurrentUser,
    staleTime: Infinity,
    // Several components read the user. Without this, each one mounting after
    // a failure would retry, flipping the page between "loading" and "error".
    retryOnMount: false,
  });
}

export function useLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: LoginRequest) => login(body),
    onSuccess: (user) => {
      clearCsrfToken(); // the server starts a new session on sign-in
      queryClient.setQueryData(CURRENT_USER_KEY, user);
    },
  });
}

/** Signs out and forgets all cached data from the previous session. */
export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: logout,
    onSettled: () => {
      clearCsrfToken();
      clearAllDrafts();
      queryClient.removeQueries();
      queryClient.setQueryData(CURRENT_USER_KEY, null);
    },
  });
}
