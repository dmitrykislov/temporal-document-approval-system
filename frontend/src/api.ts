import {
  ApiError,
  DecisionRecord,
  PendingSubmission,
  ReviewerInput,
  SubmissionInput,
  SubmissionStatus,
} from "./types";

function resolveApiBase(): string {
  // Runtime config wins (lets the same image deploy to dev/staging/prod).
  // Falls back to build-time VITE_API_BASE, then to the same-origin /api path.
  const runtime = (typeof window !== "undefined" ? window.__CONFIG__?.apiBase : undefined);
  return runtime ?? (import.meta.env.VITE_API_BASE as string | undefined) ?? "/api";
}

async function request<T>(
  path: string,
  init?: RequestInit & { signal?: AbortSignal },
): Promise<T> {
  const res = await fetch(`${resolveApiBase()}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") {
        detail = body.detail;
      } else if (Array.isArray(body?.detail)) {
        detail = body.detail
          .map((d: { msg?: string }) => d.msg ?? "invalid")
          .join("; ");
      }
    } catch {
      // body wasn't JSON; keep the statusText
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export const api = {
  listPending: (signal?: AbortSignal) =>
    request<PendingSubmission[]>("/pending", { signal }),
  submit: (s: SubmissionInput, signal?: AbortSignal) =>
    request<{ workflow_id: string }>("/submissions", {
      method: "POST",
      body: JSON.stringify(s),
      signal,
    }),
  review: (workflowId: string, r: ReviewerInput, signal?: AbortSignal) =>
    request<{ status: string; workflow_id: string }>(
      `/review/${encodeURIComponent(workflowId)}`,
      { method: "POST", body: JSON.stringify(r), signal },
    ),
  status: (workflowId: string, signal?: AbortSignal) =>
    request<SubmissionStatus>(
      `/status/${encodeURIComponent(workflowId)}`,
      { signal },
    ),
  listDecisions: (limit = 100, signal?: AbortSignal) =>
    request<DecisionRecord[]>(`/decisions?limit=${limit}`, { signal }),
  terminate: (workflowId: string, signal?: AbortSignal) =>
    request<{ status: string; workflow_id: string }>(
      `/terminate/${encodeURIComponent(workflowId)}`,
      { method: "POST", signal },
    ),
};
