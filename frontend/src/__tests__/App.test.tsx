import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient } from "@tanstack/react-query";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";

import { App } from "../App";

const server = setupServer();

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

let qc: QueryClient;
beforeEach(() => {
  // Router uses window.location which persists across tests; reset.
  window.history.pushState({}, "", "/");
  qc = new QueryClient({
    defaultOptions: {
      queries: { retry: false, staleTime: 0, gcTime: 0 },
      mutations: { retry: false },
    },
  });
});

describe("App", () => {
  it("loads pending and renders header", async () => {
    server.use(http.get("*/pending", () => HttpResponse.json([])));
    render(<App queryClient={qc} />);
    expect(
      await screen.findByRole("heading", { name: /Document Approval/i }),
    ).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByTestId("empty-state")).toBeInTheDocument(),
    );
  });

  it("submits a document and shows a success toast", async () => {
    let pending: unknown[] = [];
    server.use(
      http.get("*/pending", () => HttpResponse.json(pending)),
      http.post("*/submissions", () => {
        pending = [
          {
            workflow_id: "approval-alice-at-x.com-aaaa",
            title: "Q4",
            submitter: "alice@x.com",
            started_at: null,
          },
        ];
        return HttpResponse.json({
          workflow_id: "approval-alice-at-x.com-aaaa",
        });
      }),
    );
    render(<App queryClient={qc} />);
    await userEvent.type(await screen.findByLabelText(/Document title/i), "Q4");
    await userEvent.type(screen.getByLabelText(/Submitter email/i), "alice@x.com");
    await userEvent.type(screen.getByLabelText(/Content/i), "hi");
    await userEvent.click(
      screen.getByRole("button", { name: /submit for approval/i }),
    );

    await waitFor(() =>
      expect(screen.getByTestId("toast-success")).toBeInTheDocument(),
    );
    await waitFor(() => expect(screen.getByText("Q4")).toBeInTheDocument());
  });

  it("opens the review modal and submits APPROVED", async () => {
    server.use(
      http.get("*/pending", () =>
        HttpResponse.json([
          {
            workflow_id: "approval-alice-at-x.com-aaaa",
            title: "Q4",
            submitter: "alice@x.com",
            started_at: null,
          },
        ]),
      ),
      http.post("*/review/:wfId", () =>
        HttpResponse.json({ status: "review_submitted", workflow_id: "x" }),
      ),
    );
    render(<App queryClient={qc} />);
    await userEvent.click(await screen.findByRole("button", { name: /review/i }));
    await userEvent.click(screen.getByRole("button", { name: /^approve/i }));
    await waitFor(() =>
      expect(screen.getByTestId("toast-success")).toBeInTheDocument(),
    );
  });

  it("shows an error toast when /pending fails", async () => {
    server.use(
      http.get("*/pending", () =>
        HttpResponse.json({ detail: "boom" }, { status: 503 }),
      ),
    );
    render(<App queryClient={qc} />);
    await waitFor(
      () => expect(screen.getByTestId("toast-error")).toBeInTheDocument(),
      { timeout: 4000 },
    );
  });

  it("navigates to history page", async () => {
    server.use(
      http.get("*/pending", () => HttpResponse.json([])),
      http.get("*/decisions", () =>
        HttpResponse.json([
          {
            submission_id: "wf-old",
            title: "Old doc",
            submitter: "alice@x.com",
            decision: "APPROVED",
            reviewer: "bob@x.com",
            recorded_at: "2026-04-29T00:00:00",
          },
        ]),
      ),
    );
    render(<App queryClient={qc} />);
    await userEvent.click(await screen.findByRole("link", { name: /history/i }));
    expect(await screen.findByText("Old doc")).toBeInTheDocument();
    expect(screen.getByText("APPROVED")).toBeInTheDocument();
  });

  function deferred<T>(): { promise: Promise<T>; resolve: (v: T) => void } {
    let resolve!: (v: T) => void;
    const promise = new Promise<T>((r) => {
      resolve = r;
    });
    return { promise, resolve };
  }

  it("optimistically shows a new submission before the server returns it", async () => {
    let pending: unknown[] = [];
    const submitGate = deferred<Response>();
    server.use(
      http.get("*/pending", () => HttpResponse.json(pending)),
      http.post("*/submissions", () => submitGate.promise),
    );
    render(<App queryClient={qc} />);
    await userEvent.type(await screen.findByLabelText(/Document title/i), "Q4");
    await userEvent.type(screen.getByLabelText(/Submitter email/i), "alice@x.com");
    await userEvent.type(screen.getByLabelText(/Content/i), "hi");
    await userEvent.click(
      screen.getByRole("button", { name: /submit for approval/i }),
    );
    // Title appears in the pending list immediately, before the server replies.
    expect(
      await screen.findByRole("heading", { level: 3, name: "Q4" }),
    ).toBeInTheDocument();
    // Now let the server "respond"
    pending = [
      {
        workflow_id: "approval-real-deadbeef",
        title: "Q4",
        submitter: "alice@x.com",
        started_at: null,
      },
    ];
    submitGate.resolve(
      HttpResponse.json({ workflow_id: "approval-real-deadbeef" }),
    );
    await waitFor(() =>
      expect(screen.getByTestId("toast-success")).toBeInTheDocument(),
    );
  });

  it("optimistically removes a submission from pending on review", async () => {
    let pending: unknown[] = [
      {
        workflow_id: "approval-alice-aaaa",
        title: "Q4",
        submitter: "alice@x.com",
        started_at: null,
      },
    ];
    const reviewGate = deferred<Response>();
    server.use(
      http.get("*/pending", () => HttpResponse.json(pending)),
      http.post("*/review/:wfId", () => reviewGate.promise),
      http.get("*/decisions", () => HttpResponse.json([])),
    );
    render(<App queryClient={qc} />);
    await userEvent.click(await screen.findByRole("button", { name: /review/i }));
    await userEvent.click(screen.getByRole("button", { name: /^approve/i }));
    // Pending list shows the empty state immediately, before the server confirms.
    await waitFor(() =>
      expect(screen.getByTestId("empty-state")).toBeInTheDocument(),
    );
    pending = [];
    reviewGate.resolve(
      HttpResponse.json({
        status: "review_submitted",
        workflow_id: "approval-alice-aaaa",
      }),
    );
    await waitFor(() =>
      expect(screen.getByTestId("toast-success")).toBeInTheDocument(),
    );
  });

  it("rolls back the optimistic add when submit fails", async () => {
    server.use(
      http.get("*/pending", () => HttpResponse.json([])),
      http.post("*/submissions", () =>
        HttpResponse.json({ detail: "duplicate" }, { status: 409 }),
      ),
    );
    render(<App queryClient={qc} />);
    await userEvent.type(await screen.findByLabelText(/Document title/i), "Q4");
    await userEvent.type(screen.getByLabelText(/Submitter email/i), "alice@x.com");
    await userEvent.type(screen.getByLabelText(/Content/i), "hi");
    await userEvent.click(
      screen.getByRole("button", { name: /submit for approval/i }),
    );
    await waitFor(() =>
      expect(screen.getByTestId("toast-error")).toBeInTheDocument(),
    );
    // After rollback, the empty state is back.
    await waitFor(() =>
      expect(screen.getByTestId("empty-state")).toBeInTheDocument(),
    );
  });

  it("can terminate an orphan workflow", async () => {
    let pending = [
      {
        workflow_id: "wf-bare-1234",
        title: null,
        submitter: null,
        started_at: null,
      },
    ];
    server.use(
      http.get("*/pending", () => HttpResponse.json(pending)),
      http.post("*/terminate/:wfId", () => {
        pending = [];
        return HttpResponse.json({
          status: "terminated",
          workflow_id: "wf-bare-1234",
        });
      }),
    );
    render(<App queryClient={qc} />);
    // Wait for the Terminate button so we know the orphan row rendered
    await screen.findByRole("button", { name: /terminate/i });
    await userEvent.click(screen.getByRole("button", { name: /terminate/i }));
    await waitFor(() =>
      expect(screen.getByTestId("toast-info")).toBeInTheDocument(),
    );
  });
});
