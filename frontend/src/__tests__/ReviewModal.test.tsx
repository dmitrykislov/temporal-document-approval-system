import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ReviewModal } from "../components/ReviewModal";
import { PendingSubmission } from "../types";

const item: PendingSubmission = {
  workflow_id: "approval-alice-at-x.com-deadbeef",
  title: "Q4 review",
  submitter: "alice@x.com",
  started_at: "2026-04-29T10:00:00Z",
};

function renderOpen(onSubmit = vi.fn(), onOpenChange = vi.fn()) {
  return render(
    <ReviewModal
      item={item}
      open={true}
      onOpenChange={onOpenChange}
      onSubmit={onSubmit}
    />,
  );
}

describe("ReviewModal", () => {
  it("renders title, submitter, and three decision buttons", () => {
    renderOpen();
    expect(screen.getByText("Q4 review")).toBeInTheDocument();
    expect(screen.getByText("alice@x.com")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /approve/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /reject/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /escalate/i })).toBeInTheDocument();
  });

  it("calls onSubmit with APPROVED + reviewer", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    renderOpen(onSubmit);
    await userEvent.type(screen.getByLabelText(/Your email/i), "bob@x.com");
    await userEvent.click(screen.getByRole("button", { name: /^approve/i }));
    expect(onSubmit).toHaveBeenCalledWith("APPROVED", "bob@x.com");
  });

  it("calls onSubmit with REJECTED", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    renderOpen(onSubmit);
    await userEvent.click(screen.getByRole("button", { name: /^reject/i }));
    expect(onSubmit).toHaveBeenCalledWith("REJECTED", "");
  });

  it("calls onSubmit with ESCALATED", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    renderOpen(onSubmit);
    await userEvent.click(screen.getByRole("button", { name: /^escalate/i }));
    expect(onSubmit).toHaveBeenCalledWith("ESCALATED", "");
  });

  it("invokes onOpenChange(false) on Cancel", async () => {
    const onOpenChange = vi.fn();
    renderOpen(vi.fn(), onOpenChange);
    await userEvent.click(screen.getByRole("button", { name: /cancel/i }));
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("invokes onOpenChange(false) on Escape key", () => {
    const onOpenChange = vi.fn();
    renderOpen(vi.fn(), onOpenChange);
    fireEvent.keyDown(document.body, { key: "Escape" });
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });
});
