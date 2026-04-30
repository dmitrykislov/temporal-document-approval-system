import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";

import { api } from "../api";
import { ApiError } from "../types";

const server = setupServer();

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe("api client", () => {
  it("listPending returns parsed array", async () => {
    server.use(
      http.get("*/pending", () =>
        HttpResponse.json([
          { workflow_id: "wf-1", title: null, submitter: null, started_at: null },
        ]),
      ),
    );
    const res = await api.listPending();
    expect(res).toHaveLength(1);
    expect(res[0].workflow_id).toBe("wf-1");
  });

  it("submit POSTs JSON to /submissions", async () => {
    let captured: unknown = null;
    server.use(
      http.post("*/submissions", async ({ request }) => {
        captured = await request.json();
        return HttpResponse.json({ workflow_id: "wf-x" });
      }),
    );
    const res = await api.submit({
      title: "t",
      submitter: "a@b.com",
      content: "c",
    });
    expect(res.workflow_id).toBe("wf-x");
    expect(captured).toEqual({ title: "t", submitter: "a@b.com", content: "c" });
  });

  it("throws ApiError with detail string on 4xx", async () => {
    server.use(
      http.post("*/submissions", () =>
        HttpResponse.json({ detail: "duplicate" }, { status: 409 }),
      ),
    );
    await expect(
      api.submit({ title: "t", submitter: "a@b.com", content: "c" }),
    ).rejects.toBeInstanceOf(ApiError);
  });

  it("flattens array detail (FastAPI 422)", async () => {
    server.use(
      http.post("*/submissions", () =>
        HttpResponse.json(
          { detail: [{ msg: "bad title" }, { msg: "bad submitter" }] },
          { status: 422 },
        ),
      ),
    );
    try {
      await api.submit({ title: "", submitter: "", content: "" });
      throw new Error("should have thrown");
    } catch (e) {
      expect(e).toBeInstanceOf(ApiError);
      expect((e as ApiError).detail).toContain("bad title");
      expect((e as ApiError).detail).toContain("bad submitter");
    }
  });

  it("listDecisions hits /decisions", async () => {
    server.use(
      http.get("*/decisions", () =>
        HttpResponse.json([
          {
            submission_id: "wf-1",
            title: "Q",
            submitter: "a@b.com",
            decision: "APPROVED",
            reviewer: "r@x",
            recorded_at: "2026-04-29T00:00:00",
          },
        ]),
      ),
    );
    const res = await api.listDecisions();
    expect(res[0].decision).toBe("APPROVED");
  });
});
