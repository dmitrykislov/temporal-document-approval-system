import { useEffect, useRef, useState } from "react";
import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { api } from "../api";
import { PendingList } from "../components/PendingList";
import { ReviewModal } from "../components/ReviewModal";
import { SubmissionForm } from "../components/SubmissionForm";
import { ToastKind, ToastMsg, ToastStack, makeToastId } from "../components/Toast";
import {
  ApiError,
  Decision,
  DecisionRecord,
  PendingSubmission,
  SubmissionInput,
} from "../types";

const PENDING_KEY = ["pending"] as const;
const DECISIONS_KEY = ["decisions"] as const;

// Temporal's visibility store is eventually consistent — newly started or
// completed workflows take ~0.5–2s to appear/disappear from list_workflows().
// We schedule a follow-up invalidation so the optimistic state converges with
// the server's eventual truth.
const VISIBILITY_LAG_MS = 1500;

function detail(e: unknown, fallback: string): string {
  return e instanceof ApiError ? e.detail : e instanceof Error ? e.message : fallback;
}

function isOptimisticId(id: string): boolean {
  return id.startsWith("optimistic-");
}

export function SubmissionsPage() {
  const qc = useQueryClient();
  const [reviewing, setReviewing] = useState<PendingSubmission | null>(null);
  const [toasts, setToasts] = useState<ToastMsg[]>([]);

  const pushToast = (kind: ToastKind, text: string) =>
    setToasts((prev) => [...prev, { id: makeToastId(), kind, text }]);
  const dismissToast = (id: string) =>
    setToasts((prev) => prev.filter((t) => t.id !== id));

  const scheduleSyncWithServer = () => {
    qc.invalidateQueries({ queryKey: PENDING_KEY });
    qc.invalidateQueries({ queryKey: DECISIONS_KEY });
    setTimeout(() => {
      qc.invalidateQueries({ queryKey: PENDING_KEY });
      qc.invalidateQueries({ queryKey: DECISIONS_KEY });
    }, VISIBILITY_LAG_MS);
  };

  const pendingQuery = useQuery({
    queryKey: PENDING_KEY,
    queryFn: () => api.listPending(),
    refetchInterval: 3000,
    refetchIntervalInBackground: false,
    refetchOnWindowFocus: true,
  });

  const submitMutation = useMutation({
    mutationFn: (s: SubmissionInput) => api.submit(s),
    // Optimistically add the new submission to the pending list right away.
    onMutate: async (input) => {
      await qc.cancelQueries({ queryKey: PENDING_KEY });
      const prev = qc.getQueryData<PendingSubmission[]>(PENDING_KEY);
      const optimistic: PendingSubmission = {
        workflow_id: `optimistic-${Date.now()}-${input.title}`,
        title: input.title,
        submitter: input.submitter,
        started_at: new Date().toISOString(),
      };
      qc.setQueryData<PendingSubmission[]>(PENDING_KEY, (old) => [
        optimistic,
        ...(old ?? []),
      ]);
      return { prev, optimisticId: optimistic.workflow_id };
    },
    onSuccess: (data, input, ctx) => {
      pushToast("success", `Submitted "${input.title}"`);
      // Replace the optimistic placeholder with the real workflow id.
      qc.setQueryData<PendingSubmission[]>(PENDING_KEY, (old) =>
        (old ?? []).map((p) =>
          p.workflow_id === ctx?.optimisticId
            ? { ...p, workflow_id: data.workflow_id }
            : p,
        ),
      );
    },
    onError: (e, _input, ctx) => {
      if (ctx?.prev) qc.setQueryData(PENDING_KEY, ctx.prev);
      pushToast("error", detail(e, "Submit failed"));
    },
    onSettled: scheduleSyncWithServer,
  });

  const reviewMutation = useMutation({
    mutationFn: ({
      wfId,
      decision,
      reviewer,
    }: {
      wfId: string;
      decision: Decision;
      reviewer: string;
    }) =>
      api.review(wfId, {
        decision,
        reviewer: reviewer.trim() || null,
      }),
    // Optimistically remove the row from pending and prepend a row to history.
    onMutate: async (vars) => {
      await qc.cancelQueries({ queryKey: PENDING_KEY });
      await qc.cancelQueries({ queryKey: DECISIONS_KEY });
      const prevPending = qc.getQueryData<PendingSubmission[]>(PENDING_KEY);
      const prevDecisions = qc.getQueryData<DecisionRecord[]>(DECISIONS_KEY);
      const removed = (prevPending ?? []).find(
        (p) => p.workflow_id === vars.wfId,
      );
      qc.setQueryData<PendingSubmission[]>(PENDING_KEY, (old) =>
        (old ?? []).filter((p) => p.workflow_id !== vars.wfId),
      );
      if (removed) {
        const optimisticDecision: DecisionRecord = {
          submission_id: vars.wfId,
          title: removed.title ?? vars.wfId,
          submitter: removed.submitter ?? "(unknown)",
          decision: vars.decision,
          reviewer: vars.reviewer.trim() || null,
          recorded_at: new Date().toISOString(),
        };
        qc.setQueryData<DecisionRecord[]>(DECISIONS_KEY, (old) => [
          optimisticDecision,
          ...(old ?? []),
        ]);
      }
      return { prevPending, prevDecisions };
    },
    onSuccess: (_, vars) => {
      pushToast("success", `Decision ${vars.decision} recorded`);
      setReviewing(null);
    },
    onError: (e, _vars, ctx) => {
      if (ctx?.prevPending) qc.setQueryData(PENDING_KEY, ctx.prevPending);
      if (ctx?.prevDecisions) qc.setQueryData(DECISIONS_KEY, ctx.prevDecisions);
      pushToast("error", detail(e, "Review failed"));
    },
    onSettled: scheduleSyncWithServer,
  });

  const terminateMutation = useMutation({
    mutationFn: (wfId: string) => api.terminate(wfId),
    onMutate: async (wfId) => {
      await qc.cancelQueries({ queryKey: PENDING_KEY });
      const prev = qc.getQueryData<PendingSubmission[]>(PENDING_KEY);
      qc.setQueryData<PendingSubmission[]>(PENDING_KEY, (old) =>
        (old ?? []).filter((p) => p.workflow_id !== wfId),
      );
      return { prev };
    },
    onSuccess: () => {
      pushToast("info", "Workflow terminated");
    },
    onError: (e, _wfId, ctx) => {
      if (ctx?.prev) qc.setQueryData(PENDING_KEY, ctx.prev);
      pushToast("error", detail(e, "Terminate failed"));
    },
    onSettled: scheduleSyncWithServer,
  });

  const lastError = useRef<unknown>(null);
  useEffect(() => {
    if (pendingQuery.error && pendingQuery.error !== lastError.current) {
      lastError.current = pendingQuery.error;
      pushToast("error", detail(pendingQuery.error, "Failed to load pending"));
    }
  });

  return (
    <>
      <div className="grid gap-6 grid-cols-1 lg:grid-cols-[400px_1fr]">
        <section className="card h-fit">
          <h2 className="m-0 mb-4 text-base font-semibold">
            Submit a document
          </h2>
          <SubmissionForm
            onSubmit={async (s) => {
              try {
                await submitMutation.mutateAsync(s);
              } catch {
                // onError already surfaced a toast; swallow so the form
                // doesn't bubble an unhandled rejection.
              }
            }}
          />
        </section>

        <section className="card">
          <PendingList
            items={pendingQuery.data ?? []}
            onReview={(item) => {
              if (isOptimisticId(item.workflow_id)) {
                pushToast(
                  "info",
                  "Hold on — submission is still being registered",
                );
                return;
              }
              setReviewing(item);
            }}
            onTerminate={(item) => {
              terminateMutation.mutate(item.workflow_id);
            }}
            onRefresh={() =>
              qc.invalidateQueries({ queryKey: PENDING_KEY })
            }
            loading={pendingQuery.isFetching}
          />
        </section>
      </div>

      {reviewing && (
        <ReviewModal
          item={reviewing}
          open={!!reviewing}
          onOpenChange={(open) => !open && setReviewing(null)}
          onSubmit={async (decision, reviewer) => {
            try {
              await reviewMutation.mutateAsync({
                wfId: reviewing.workflow_id,
                decision,
                reviewer,
              });
            } catch {
              // onError already surfaced a toast.
            }
          }}
        />
      )}

      <ToastStack toasts={toasts} onDismiss={dismissToast} />
    </>
  );
}
