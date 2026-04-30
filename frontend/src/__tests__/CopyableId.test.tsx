import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { CopyableId } from "../components/CopyableId";

describe("CopyableId", () => {
  it("renders the value", () => {
    render(<CopyableId value="approval-alice-deadbeef" />);
    expect(screen.getByText("approval-alice-deadbeef")).toBeInTheDocument();
  });

  it("copies to clipboard on click and shows confirmation", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    render(<CopyableId value="abc-123" />);
    await userEvent.click(screen.getByRole("button"));
    expect(writeText).toHaveBeenCalledWith("abc-123");
    await waitFor(() =>
      expect(screen.getByRole("button")).toHaveAccessibleName(/copied/i),
    );
  });
});
