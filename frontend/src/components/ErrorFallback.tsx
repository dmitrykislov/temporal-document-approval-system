import { FallbackProps } from "react-error-boundary";

export function ErrorFallback({ error, resetErrorBoundary }: FallbackProps) {
  return (
    <div
      role="alert"
      className="max-w-[520px] mx-auto my-16 p-6 bg-surface border border-border rounded-[10px] shadow-soft text-center"
    >
      <h2 className="m-0 mb-2 text-lg text-danger">Something went wrong</h2>
      <p className="text-muted mb-4 break-words">{error.message}</p>
      <button
        type="button"
        className="btn btn-primary"
        onClick={resetErrorBoundary}
      >
        Try again
      </button>
    </div>
  );
}
