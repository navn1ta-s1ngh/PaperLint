// Thin fetch wrapper around apps/api. Contains no business logic or rule
// interpretation (spec §6.3) -- it forwards requests and returns
// whatever the API responds with.

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
    credentials: "include",
  });

  if (!response.ok) {
    throw new ApiError(response.status, `${init?.method ?? "GET"} ${path} failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export const apiClient = {
  health: () => request<{ status: string }>("/health"),
  // Remaining methods (projects, versions, reports) are added alongside
  // their routers as each backend phase lands (spec §15) -- see
  // apps/api/app/routers for the current placeholder endpoints.
};
