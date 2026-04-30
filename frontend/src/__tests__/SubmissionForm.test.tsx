import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SubmissionForm } from "../components/SubmissionForm";

describe("SubmissionForm", () => {
  it("shows validation errors for blank fields", async () => {
    const onSubmit = vi.fn();
    render(<SubmissionForm onSubmit={onSubmit} />);
    await userEvent.click(screen.getByRole("button", { name: /submit/i }));
    expect(await screen.findByText("Title is required")).toBeInTheDocument();
    expect(screen.getByText("Submitter is required")).toBeInTheDocument();
    expect(screen.getByText("Content is required")).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("rejects malformed email", async () => {
    const onSubmit = vi.fn();
    render(<SubmissionForm onSubmit={onSubmit} />);
    await userEvent.type(screen.getByLabelText(/Document title/i), "Q4");
    await userEvent.type(screen.getByLabelText(/Submitter email/i), "not-an-email");
    await userEvent.type(screen.getByLabelText(/Content/i), "hi");
    await userEvent.click(screen.getByRole("button", { name: /submit/i }));
    expect(await screen.findByText(/valid email/i)).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("submits valid input and clears the form", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    render(<SubmissionForm onSubmit={onSubmit} />);
    await userEvent.type(screen.getByLabelText(/Document title/i), "Q4");
    await userEvent.type(screen.getByLabelText(/Submitter email/i), "alice@x.com");
    await userEvent.type(screen.getByLabelText(/Content/i), "review this");
    await userEvent.click(screen.getByRole("button", { name: /submit/i }));
    await waitFor(() =>
      expect(onSubmit).toHaveBeenCalledWith({
        title: "Q4",
        submitter: "alice@x.com",
        content: "review this",
      }),
    );
    await waitFor(() =>
      expect(
        (screen.getByLabelText(/Document title/i) as HTMLInputElement).value,
      ).toBe(""),
    );
  });

  it("disables the button while submitting", async () => {
    let resolve!: () => void;
    const onSubmit = vi.fn(
      () => new Promise<void>((r) => { resolve = r; }),
    );
    render(<SubmissionForm onSubmit={onSubmit} />);
    await userEvent.type(screen.getByLabelText(/Document title/i), "Q4");
    await userEvent.type(screen.getByLabelText(/Submitter email/i), "a@b.com");
    await userEvent.type(screen.getByLabelText(/Content/i), "x");
    await userEvent.click(screen.getByRole("button", { name: /submit/i }));
    expect(
      await screen.findByRole("button", { name: /submitting/i }),
    ).toBeDisabled();
    resolve();
  });
});
