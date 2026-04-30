import { describe, expect, it, vi } from "vitest";
import { render, screen, act, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ToastStack, makeToastId } from "../components/Toast";

describe("ToastStack", () => {
  it("renders all toasts with their kinds", () => {
    render(
      <ToastStack
        toasts={[
          { id: "a", kind: "success", text: "ok!" },
          { id: "b", kind: "error", text: "boom" },
        ]}
        onDismiss={vi.fn()}
      />,
    );
    expect(screen.getByTestId("toast-success")).toHaveTextContent("ok!");
    expect(screen.getByTestId("toast-error")).toHaveTextContent("boom");
  });

  it("auto-dismisses after timeout", () => {
    vi.useFakeTimers();
    const onDismiss = vi.fn();
    render(
      <ToastStack
        toasts={[{ id: "x", kind: "info", text: "hi" }]}
        onDismiss={onDismiss}
      />,
    );
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(onDismiss).toHaveBeenCalledWith("x");
    vi.useRealTimers();
  });

  it("dismisses on close button click", async () => {
    const onDismiss = vi.fn();
    render(
      <ToastStack
        toasts={[{ id: "y", kind: "info", text: "hi" }]}
        onDismiss={onDismiss}
      />,
    );
    await userEvent.click(
      screen.getByRole("button", { name: /dismiss notification/i }),
    );
    expect(onDismiss).toHaveBeenCalledWith("y");
  });

  it("pauses auto-dismiss on hover", () => {
    vi.useFakeTimers();
    const onDismiss = vi.fn();
    render(
      <ToastStack
        toasts={[{ id: "z", kind: "info", text: "hi" }]}
        onDismiss={onDismiss}
      />,
    );
    const toast = screen.getByTestId("toast-info");
    fireEvent.mouseEnter(toast);
    act(() => {
      vi.advanceTimersByTime(10000);
    });
    expect(onDismiss).not.toHaveBeenCalled();
    fireEvent.mouseLeave(toast);
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(onDismiss).toHaveBeenCalledWith("z");
    vi.useRealTimers();
  });
});

describe("makeToastId", () => {
  it("returns unique strings", () => {
    const a = makeToastId();
    const b = makeToastId();
    expect(a).not.toEqual(b);
    expect(typeof a).toBe("string");
  });
});
