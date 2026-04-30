import { useQuery } from "@tanstack/react-query";

import { api } from "../api";
import { CopyableId } from "../components/CopyableId";
import { Decision } from "../types";

const DECISION_BADGE: Record<Decision, string> = {
  APPROVED: "bg-success/10 text-success ring-1 ring-inset ring-success/30",
  REJECTED: "bg-danger/10 text-danger ring-1 ring-inset ring-danger/30",
  ESCALATED: "bg-warning/10 text-warning ring-1 ring-inset ring-warning/30",
};

function formatDate(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

export function HistoryPage() {
  const { data, isFetching, error, refetch } = useQuery({
    queryKey: ["decisions"],
    queryFn: () => api.listDecisions(),
    refetchInterval: 5000,
    refetchIntervalInBackground: false,
    refetchOnWindowFocus: true,
  });

  return (
    <section className="card">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-base font-semibold m-0">Decision history</h2>
          <p className="text-muted text-xs m-0 mt-0.5">
            {data?.length
              ? `${data.length} decision${data.length === 1 ? "" : "s"} recorded`
              : "No decisions yet"}
          </p>
        </div>
        <button
          className="btn btn-ghost text-xs"
          onClick={() => refetch()}
          disabled={isFetching}
          aria-label="refresh-history"
        >
          {isFetching ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      {error && (
        <div
          className="py-7 text-center text-sm text-danger border-2 border-dashed border-danger/30 rounded-lg"
          role="alert"
        >
          {error instanceof Error ? error.message : "Failed to load history"}
        </div>
      )}

      {!error && (data ?? []).length === 0 && (
        <div
          className="py-12 text-center border-2 border-dashed border-border rounded-lg"
          data-testid="empty-history"
        >
          <div className="text-muted text-sm">
            {isFetching ? "Loading…" : "No decisions recorded yet."}
          </div>
        </div>
      )}

      {(data ?? []).length > 0 && (
        <ul
          className="m-0 p-0 list-none divide-y divide-border"
          aria-label="history-list"
        >
          {data!.map((d) => (
            <li
              key={d.submission_id}
              className="flex items-start justify-between py-4 first:pt-2 last:pb-2 gap-4"
            >
              <div className="flex-1 min-w-0">
                <h3 className="m-0 text-sm font-semibold text-ink">
                  {d.title}
                </h3>
                <div className="text-muted text-xs mt-1">
                  From{" "}
                  <span className="text-ink/80 font-medium">
                    {d.submitter}
                  </span>
                  {d.reviewer && (
                    <>
                      {" · reviewed by "}
                      <span className="text-ink/80 font-medium">
                        {d.reviewer}
                      </span>
                    </>
                  )}
                  {` · ${formatDate(d.recorded_at)}`}
                </div>
                <div className="mt-1.5">
                  <CopyableId value={d.submission_id} />
                </div>
              </div>
              <span
                className={`px-2.5 py-1 rounded-full text-xs font-semibold whitespace-nowrap ${DECISION_BADGE[d.decision]}`}
              >
                {d.decision}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
