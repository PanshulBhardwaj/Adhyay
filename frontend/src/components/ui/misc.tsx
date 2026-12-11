"use client";

import { motion } from "framer-motion";
import * as React from "react";
import { cn } from "@/lib/utils";

export function Badge({ tone = "neutral", className, ...props }: React.HTMLAttributes<HTMLSpanElement> & { tone?: "neutral" | "lime" | "blue" | "ok" | "danger" | "outline" }) {
  const tones = {
    neutral: "bg-card-tint text-muted", lime: "bg-lime text-lime-ink", blue: "bg-blue-soft text-blue",
    ok: "bg-ok-soft text-ok", danger: "bg-danger-soft text-danger", outline: "border border-line text-muted",
  };
  return <span className={cn("inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium", tones[tone], className)} {...props} />;
}

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn("animate-pulse rounded-2xl bg-track/60", className)} />;
}

/** Progress bar that animates to its value when it mounts or changes. */
export function ProgressBar({ value, label, className }: { value: number; label: string; className?: string }) {
  const v = Math.max(0, Math.min(100, value));
  return (
    <div className={cn("h-1.5 w-full overflow-hidden rounded-full bg-track", className)} role="progressbar" aria-label={label} aria-valuenow={Math.round(v)} aria-valuemin={0} aria-valuemax={100}>
      <motion.div className="h-full rounded-full bg-blue" initial={{ width: 0 }} animate={{ width: `${v}%` }} transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }} />
    </div>
  );
}

export function EmptyState({ icon, title, body, action }: { icon?: React.ReactNode; title: string; body: string; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-10 text-center">
      {icon && <div className="mb-1 grid h-11 w-11 place-items-center rounded-2xl bg-card-tint text-muted">{icon}</div>}
      <p className="font-medium text-ink">{title}</p>
      <p className="max-w-sm text-sm text-muted">{body}</p>
      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}

export function PageHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="font-serif text-[30px] font-semibold leading-tight tracking-[-0.015em] text-ink sm:text-[34px]">{title}</h1>
        {subtitle && <p className="mt-1.5 max-w-2xl text-[15px] text-muted">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export function Alert({ tone = "info", children }: { tone?: "info" | "danger" | "ok"; children: React.ReactNode }) {
  const t = { info: "bg-blue-soft text-[#1622a8]", danger: "bg-danger-soft text-danger", ok: "bg-ok-soft text-ok" }[tone];
  return <div role={tone === "danger" ? "alert" : "status"} className={cn("rounded-2xl px-4 py-3 text-sm", t)}>{children}</div>;
}
