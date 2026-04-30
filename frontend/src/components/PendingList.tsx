import { PendingSubmission } from "../types";
import { CopyableId } from "./CopyableId";

interface Props {
  items: PendingSubmission[];
  onReview: (item: PendingSubmission) => void;
  onTerminate: (item: PendingSubmission) => void;
  onRefresh: () => void;
  loading: boolean;
}

function formatDate(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

function fallbackTitleFromId(workflowId: string): string {
  // approval-<safe-submitter>-<sha>; surface the email-ish part
  const m = workflowId.match(/^approval-(.+?)-[0-9a-f]{8,}$/);
  if (m) return m[1].replace(/-at-/g, "@").replace(/_/g, "/");
  return workflowId;
}

export function PendingList({
  items,
  onReview,
  onTerminate,
  onRefresh,
  loading,
}: Props) {
  return (
    <>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-base font-semibold m-0">Pending approvals</h2>
          <p className="text-muted text-xs m-0 mt-0.5">
            {items.length === 0
              ? "Nothing waiting"
              : `${items.length} awaiting review`}
          </p>
        </div>
        <button
          className="btn btn-ghost text-xs"
          onClick={onRefresh}
          disabled={loading}
          aria-label="refresh-pending"
        >
          {loading ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      {items.length === 0 ? (
        <EmptyState loading={loading} />
      ) : (
        <ul className="m-0 p-0 list-none divide-y divide-border" aria-label="pending-list">
          {items.map((item) => (
            <PendingRow
              key={item.workflow_id}
              item={item}
              onReview={onReview}
              onTerminate={onTerminate}
            />
          ))}
        </ul>
      )}
    </>
  );
}

function EmptyState({ loading }: { loading: boolean }) {
  return (
    <div
      className="py-12 text-center border-2 border-dashed border-border rounded-lg"
      data-testid="empty-state"
    >
      <div className="text-muted text-sm mb-1">
        {loading ? "Loading…" : "No pending submissions"}
      </div>
      {!loading && (
        <div className="text-slate-400 text-xs">
          Submit a document on the left to get started.
        </div>
      )}
    </div>
  );
}

function PendingRow({
  item,
  onReview,
  onTerminate,
}: {
  item: PendingSubmission;
  onReview: (i: PendingSubmission) => void;
  onTerminate: (i: PendingSubmission) => void;
}) {
  const title = item.title?.trim() || fallbackTitleFromId(item.workflow_id);
  const submitter = item.submitter?.trim();
  const isOrphan = !item.title && !item.submitter;

  return (
    <li className="flex items-start justify-between gap-4 py-4 first:pt-2 last:pb-2">
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <h3 className="m-0 text-sm font-semibold text-ink truncate">
            {title}
          </h3>
          {isOrphan && (
            <span
              className="text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-amber-100 text-amber-800"
              title="Started without metadata; usually a leftover from an old test"
            >
              orphan
            </span>
          )}
        </div>
        <div className="text-muted text-xs mt-1">
          {submitter ? (
            <span>From <span className="text-ink/80 font-medium">{submitter}</span></span>
          ) : (
            <span className="italic">No submitter</span>
          )}
          {item.started_at && (
            <span> · started {formatDate(item.started_at)}</span>
          )}
        </div>
        <div className="mt-1.5">
          <CopyableId value={item.workflow_id} />
        </div>
      </div>
      <div className="flex flex-col gap-2 shrink-0">
        <button
          className="btn btn-primary"
          onClick={() => onReview(item)}
          title="Review this submission"
        >
          Review
        </button>
        {isOrphan && (
          <button
            className="btn btn-ghost text-xs"
            onClick={() => onTerminate(item)}
            title="Terminate this stale workflow"
          >
            Terminate
          </button>
        )}
      </div>
    </li>
  );
}
