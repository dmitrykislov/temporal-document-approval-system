import * as Dialog from "@radix-ui/react-dialog";
import { FormEvent, useState } from "react";
import { Decision, PendingSubmission } from "../types";
import { CopyableId } from "./CopyableId";

interface Props {
  item: PendingSubmission;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit: (decision: Decision, reviewer: string) => Promise<void>;
}

export function ReviewModal({ item, open, onOpenChange, onSubmit }: Props) {
  const [reviewer, setReviewer] = useState("");
  const [submitting, setSubmitting] = useState<Decision | null>(null);

  async function decide(decision: Decision, e?: FormEvent) {
    e?.preventDefault();
    setSubmitting(decision);
    try {
      await onSubmit(decision, reviewer);
    } finally {
      setSubmitting(null);
    }
  }

  const title = item.title?.trim() || "Untitled submission";

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-slate-900/45 z-50 animate-slideIn" />
        <Dialog.Content
          className="fixed left-1/2 top-1/2 z-50 -translate-x-1/2 -translate-y-1/2 w-[480px] max-w-[calc(100vw-32px)] bg-surface rounded-xl shadow-lg2 p-6"
          aria-describedby={undefined}
        >
          <Dialog.Title className="m-0 mb-4 text-lg font-semibold">
            Review submission
          </Dialog.Title>

          <div className="mb-4 p-3 rounded-lg bg-bg/60 border border-border">
            <div className="font-semibold text-sm text-ink mb-1">{title}</div>
            <div className="text-xs text-muted">
              {item.submitter
                ? <>From <span className="text-ink/80 font-medium">{item.submitter}</span></>
                : <span className="italic">No submitter recorded</span>}
            </div>
            <div className="mt-1.5">
              <CopyableId value={item.workflow_id} />
            </div>
          </div>

          <div className="mb-4">
            <label
              htmlFor="reviewer"
              className="block text-[13px] font-medium text-slate-700 mb-1.5"
            >
              Your email <span className="text-muted">(optional)</span>
            </label>
            <input
              id="reviewer"
              className="field-input"
              value={reviewer}
              onChange={(e) => setReviewer(e.target.value)}
              placeholder="reviewer@example.com"
            />
          </div>

          <div className="grid grid-cols-3 gap-2">
            <button
              className="btn btn-success"
              onClick={() => decide("APPROVED")}
              disabled={!!submitting}
              aria-busy={submitting === "APPROVED"}
            >
              {submitting === "APPROVED" ? "…" : "Approve"}
            </button>
            <button
              className="btn btn-danger"
              onClick={() => decide("REJECTED")}
              disabled={!!submitting}
              aria-busy={submitting === "REJECTED"}
            >
              {submitting === "REJECTED" ? "…" : "Reject"}
            </button>
            <button
              className="btn btn-warning"
              onClick={() => decide("ESCALATED")}
              disabled={!!submitting}
              aria-busy={submitting === "ESCALATED"}
            >
              {submitting === "ESCALATED" ? "…" : "Escalate"}
            </button>
          </div>

          <div className="mt-3 flex justify-end">
            <Dialog.Close asChild>
              <button
                className="btn btn-ghost text-sm"
                disabled={!!submitting}
              >
                Cancel
              </button>
            </Dialog.Close>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
