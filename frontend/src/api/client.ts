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

type Method = "GET" | "POST" | "PATCH";

const NETWORK_ERROR: ApiErrorBody = {
  code: "NETWORK_ERROR",
  message: "The server could not be reached. Check your connection and try again.",
};

const CSRF_ENDPOINT = "/api/auth/csrf";
const CSRF_HEADER = "X-CSRFToken";

// The CSRF token is tied to the session, so it is cached until the session
// changes (sign in / sign out) or the server says it is no longer valid.
let csrfToken: string | null = null;

/** Forget the cached CSRF token (call after signing in or out). */
export function clearCsrfToken(): void {
  csrfToken = null;
}

/** Returns the cached CSRF token, fetching a new one if needed. */
async function getCsrfToken(): Promise<string> {
  if (csrfToken === null) {
    const { csrf_token } = await send<{ csrf_token: string }>("GET", CSRF_ENDPOINT);
    csrfToken = csrf_token;
  }
  return csrfToken;
}

/** Reads the error envelope from a failed response, if it has one. */
async function readErrorBody(response: Response): Promise<ApiErrorBody> {
  try {
    const data = (await response.json()) as { error?: ApiErrorBody };
    return data.error ?? NETWORK_ERROR;
  } catch {
    return NETWORK_ERROR;
  }
}

/** Sends one request and parses the JSON response, or throws `ApiError`. */
async function send<T>(
  method: Method,
  path: string,
  body?: unknown,
  headers: Record<string, string> = {},
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      method,
      credentials: "same-origin",
      headers: {
        Accept: "application/json",
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
        ...headers,
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, NETWORK_ERROR);
  }
  if (!response.ok) {
    throw new ApiError(response.status, await readErrorBody(response));
  }
  return (await response.json()) as T;
}

/** Sends a state-changing request with a CSRF token, retrying once if the
 *  token has expired (for example after the session timed out). */
async function sendWithCsrf<T>(method: Method, path: string, body?: unknown): Promise<T> {
  try {
    return await send<T>(method, path, body, { [CSRF_HEADER]: await getCsrfToken() });
  } catch (error) {
    if (error instanceof ApiError && error.code === "CSRF_FAILED") {
      clearCsrfToken();
      return send<T>(method, path, body, { [CSRF_HEADER]: await getCsrfToken() });
    }
    throw error;
  }
}

export function apiGet<T>(path: string): Promise<T> {
  return send<T>("GET", path);
}

/** One page of results, as every paginated endpoint returns it. */
export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

/** GETs an unpaged list endpoint (`{"items": [...]}`) and returns the items. */
export async function apiGetItems<T>(path: string): Promise<T[]> {
  return (await apiGet<{ items: T[] }>(path)).items;
}

/** Builds a query string, leaving out empty values (a filter that is not set). */
export function queryString(params: Record<string, string | number>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== "") search.set(key, String(value));
  }
  return search.toString();
}

export function apiPost<T>(path: string, body?: unknown): Promise<T> {
  return sendWithCsrf<T>("POST", path, body);
}

export function apiPatch<T>(path: string, body: unknown): Promise<T> {
  return sendWithCsrf<T>("PATCH", path, body);
}
