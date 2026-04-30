import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PendingList } from "../components/PendingList";
import { PendingSubmission } from "../types";

const sample: PendingSubmission[] = [
  {
    workflow_id: "approval-alice-at-x.com-deadbeef",
    title: "Q4 review",
    submitter: "alice@x.com",
    started_at: "2026-04-29T10:00:00Z",
  },
  {
    workflow_id: "wf-bare-1234",
    title: null,
    submitter: null,
    started_at: null,
  },
];

const noop = vi.fn();

describe("PendingList", () => {
  it("renders empty state when there are no items", () => {
    render(
      <PendingList
        items={[]}
        onReview={noop}
        onTerminate={noop}
        onRefresh={noop}
        loading={false}
      />,
    );
    expect(screen.getByTestId("empty-state")).toHaveTextContent(/no pending/i);
  });

  it("shows a loading message when refreshing with no data", () => {
    render(
      <PendingList
        items={[]}
        onReview={noop}
        onTerminate={noop}
        onRefresh={noop}
        loading={true}
      />,
    );
    expect(screen.getByTestId("empty-state")).toHaveTextContent(/loading/i);
  });

  it("renders the title prominently for normal items", () => {
    render(
      <PendingList
        items={[sample[0]]}
        onReview={noop}
        onTerminate={noop}
        onRefresh={noop}
        loading={false}
      />,
    );
    expect(
      screen.getByRole("heading", { level: 3, name: "Q4 review" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/alice@x\.com/)).toBeInTheDocument();
  });

  it("marks orphans with a badge and shows Terminate button", () => {
    render(
      <PendingList
        items={[sample[1]]}
        onReview={noop}
        onTerminate={noop}
        onRefresh={noop}
        loading={false}
      />,
    );
    expect(screen.getByText(/orphan/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /terminate/i })).toBeInTheDocument();
  });

  it("invokes onReview for normal items", async () => {
    const onReview = vi.fn();
    render(
      <PendingList
        items={sample}
        onReview={onReview}
        onTerminate={noop}
        onRefresh={noop}
        loading={false}
      />,
    );
    await userEvent.click(screen.getAllByRole("button", { name: /^review$/i })[0]);
    expect(onReview).toHaveBeenCalledWith(sample[0]);
  });

  it("invokes onTerminate for orphan items", async () => {
    const onTerminate = vi.fn();
    render(
      <PendingList
        items={[sample[1]]}
        onReview={noop}
        onTerminate={onTerminate}
        onRefresh={noop}
        loading={false}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: /terminate/i }));
    expect(onTerminate).toHaveBeenCalledWith(sample[1]);
  });

  it("invokes onRefresh on click", async () => {
    const onRefresh = vi.fn();
    render(
      <PendingList
        items={sample}
        onReview={noop}
        onTerminate={noop}
        onRefresh={onRefresh}
        loading={false}
      />,
    );
    await userEvent.click(screen.getByLabelText("refresh-pending"));
    expect(onRefresh).toHaveBeenCalled();
  });

  it("falls back to a derived title from workflow id when title is null", () => {
    render(
      <PendingList
        items={[
          {
            workflow_id: "approval-bob-at-corp.com-deadbeef0123",
            title: null,
            submitter: null,
            started_at: null,
          },
        ]}
        onReview={noop}
        onTerminate={noop}
        onRefresh={noop}
        loading={false}
      />,
    );
    // Decoded "-at-" → "@"
    expect(screen.getByText("bob@corp.com")).toBeInTheDocument();
  });
});
