// Thin wrapper around fetch for the same-origin JSON API.
// Phase 2 adds the CSRF header and 401 handling here, in one place.

/** Shape of the server's error envelope: {"error": {...}}. */
export interface ApiErrorBody {
  code: string;
  message: string;
  fields?: Record<string, string>;
}

/** Error thrown for any non-2xx response, carrying the server's envelope. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly fields: Record<string, string>;

  constructor(status: number, body: ApiErrorBody) {
    super(body.message);
    this.name = "ApiError";
    this.status = status;
    this.code = body.code;
    this.fields = body.fields ?? {};
  }
}

const FALLBACK_ERROR: ApiErrorBody = {
  code: "NETWORK_ERROR",
  message: "The server could not be reached. Please try again.",
};

/** Reads the error envelope from a failed response, if it has one. */
async function readErrorBody(response: Response): Promise<ApiErrorBody> {
  try {
    const data = (await response.json()) as { error?: ApiErrorBody };
    return data.error ?? FALLBACK_ERROR;
  } catch {
    return FALLBACK_ERROR;
  }
}

/** GETs `path` and returns the parsed JSON body, or throws `ApiError`. */
export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(path, {
    credentials: "same-origin",
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new ApiError(response.status, await readErrorBody(response));
  }
  return (await response.json()) as T;
}
