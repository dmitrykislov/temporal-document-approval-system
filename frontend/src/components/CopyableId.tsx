import { useState } from "react";

interface Props {
  value: string;
  className?: string;
}

export function CopyableId({ value, className = "" }: Props) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard unavailable; ignore */
    }
  }

  return (
    <button
      type="button"
      onClick={copy}
      className={`inline-flex items-center gap-1 font-mono text-[11px] text-slate-500 hover:text-slate-800 transition-colors ${className}`}
      aria-label={copied ? "Copied" : `Copy workflow ID ${value}`}
      title={value}
    >
      <span className="truncate max-w-[28ch]">{value}</span>
      <span className="text-[10px]">{copied ? "✓" : "⧉"}</span>
    </button>
  );
}
