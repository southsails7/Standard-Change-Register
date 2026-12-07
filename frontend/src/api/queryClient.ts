// TanStack Query client with app-wide behaviour.
import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";

import { CURRENT_USER_KEY } from "../auth/useAuth";
import { ApiError } from "./client";

/** Creates the query client. Any 401 from the API (for example after the
 *  30-minute session timeout) marks the user as signed out, and the route
 *  guards then redirect to /login. */
export function createQueryClient(): QueryClient {
  const onError = (error: Error) => {
    if (error instanceof ApiError && error.status === 401) {
      client.setQueryData(CURRENT_USER_KEY, null);
    }
  };
  const client: QueryClient = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: { retry: false, refetchOnWindowFocus: false },
    },
  });
  return client;
}
