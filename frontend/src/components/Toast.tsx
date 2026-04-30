import { useCallback, useEffect, useRef, useState } from "react";

export type ToastKind = "success" | "error" | "info";

export interface ToastMsg {
  id: string;
  kind: ToastKind;
  text: string;
}

interface Props {
  toasts: ToastMsg[];
  onDismiss: (id: string) => void;
}

const AUTO_DISMISS_MS = 4000;

const KIND_CLASS: Record<ToastKind, string> = {
  success: "bg-success",
  error: "bg-danger",
  info: "bg-slate-800",
};

export function ToastStack({ toasts, onDismiss }: Props) {
  return (
    <div
      className="fixed bottom-6 right-6 z-[60] flex flex-col gap-2"
      role="status"
      aria-live="polite"
    >
      {toasts.map((t) => (
        <ToastItem key={t.id} toast={t} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

function ToastItem({
  toast,
  onDismiss,
}: {
  toast: ToastMsg;
  onDismiss: (id: string) => void;
}) {
  const [paused, setPaused] = useState(false);
  const remaining = useRef(AUTO_DISMISS_MS);
  const startedAt = useRef<number>(Date.now());

  useEffect(() => {
    if (paused) return;
    startedAt.current = Date.now();
    const timer = setTimeout(() => onDismiss(toast.id), remaining.current);
    return () => {
      clearTimeout(timer);
      remaining.current = Math.max(
        0,
        remaining.current - (Date.now() - startedAt.current),
      );
    };
  }, [toast.id, paused, onDismiss]);

  const dismiss = useCallback(() => onDismiss(toast.id), [toast.id, onDismiss]);

  return (
    <div
      className={`flex items-center gap-3 min-w-[240px] pl-4 pr-3 py-3 rounded-lg text-sm text-white shadow-lg2 animate-slideIn ${KIND_CLASS[toast.kind]}`}
      data-testid={`toast-${toast.kind}`}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
    >
      <span className="flex-1">{toast.text}</span>
      <button
        type="button"
        className="bg-transparent border-0 text-inherit text-lg leading-none px-2 py-1 rounded cursor-pointer opacity-85 hover:opacity-100 hover:bg-white/15"
        aria-label="Dismiss notification"
        onClick={dismiss}
      >
        ×
      </button>
    </div>
  );
}

export function makeToastId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `toast-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}
