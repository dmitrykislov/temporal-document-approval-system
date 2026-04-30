import { http, HttpResponse } from "msw";

import { DecisionRecord, PendingSubmission } from "../types";

export interface MockState {
  pending: PendingSubmission[];
  decisions: DecisionRecord[];
  submitOverride?: () => Response | Promise<Response>;
  reviewOverride?: () => Response | Promise<Response>;
  pendingError?: { status: number; detail: string };
}

export const initialState: MockState = {
  pending: [],
  decisions: [],
};

export function makeHandlers(state: MockState) {
  return [
    http.get("*/pending", () => {
      if (state.pendingError) {
        return HttpResponse.json(
          { detail: state.pendingError.detail },
          { status: state.pendingError.status },
        );
      }
      return HttpResponse.json(state.pending);
    }),
    http.post("*/submissions", async () => {
      if (state.submitOverride) return state.submitOverride();
      const id = `approval-mock-${state.pending.length + 1}`;
      const next: PendingSubmission = {
        workflow_id: id,
        title: "Mock title",
        submitter: "alice@x.com",
        started_at: new Date().toISOString(),
      };
      state.pending = [...state.pending, next];
      return HttpResponse.json({ workflow_id: id });
    }),
    http.post("*/review/:wfId", async ({ params }) => {
      if (state.reviewOverride) return state.reviewOverride();
      const wfId = params.wfId as string;
      state.pending = state.pending.filter((p) => p.workflow_id !== wfId);
      return HttpResponse.json({
        status: "review_submitted",
        workflow_id: wfId,
      });
    }),
    http.get("*/decisions", () => HttpResponse.json(state.decisions)),
    http.get("*/status/:wfId", ({ params }) =>
      HttpResponse.json({
        submission_id: params.wfId,
        title: "Mock",
        submitter: "alice@x.com",
        review_received: false,
        decision: null,
        reviewer: null,
      }),
    ),
  ];
}
