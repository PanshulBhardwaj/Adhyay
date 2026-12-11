"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(({ className, ...props }, ref) => (
  <input ref={ref} className={cn(
    "h-11 w-full rounded-2xl border border-line bg-white px-4 text-[15px] text-ink placeholder:text-faint transition-shadow",
    "focus:border-blue/40 focus:shadow-[0_0_0_4px_var(--blue-soft)] focus:outline-none aria-[invalid=true]:border-danger", className)} {...props} />
));
Input.displayName = "Input";

export function Label({ className, ...props }: React.LabelHTMLAttributes<HTMLLabelElement>) {
  return <label className={cn("mb-1.5 block text-sm font-medium text-ink", className)} {...props} />;
}

export function FieldError({ id, children }: { id?: string; children?: React.ReactNode }) {
  if (!children) return null;
  return <p id={id} role="alert" className="mt-1.5 text-sm text-danger">{children}</p>;
}

/** Segmented choice (radio group) used for subject / exam target / confidence. */
export function Segmented<T extends string>({ name, value, onChange, options, label, className }: {
  name: string; value: T | null; onChange: (v: T) => void; options: { value: T; label: string; hint?: string }[]; label: string; className?: string;
}) {
  return (
    <fieldset className={className}>
      <legend className="mb-1.5 block text-sm font-medium text-ink">{label}</legend>
      <div className="flex flex-wrap gap-2" role="radiogroup">
        {options.map((o) => {
          const active = value === o.value;
          return (
            <label key={o.value} className={cn(
              "cursor-pointer rounded-full border px-4 py-2 text-sm transition-colors has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-blue",
              active ? "border-ink bg-ink text-white" : "border-line bg-white text-ink hover:border-black/20")}>
              <input type="radio" name={name} value={o.value} checked={active} onChange={() => onChange(o.value)} className="sr-only" />
              {o.label}{o.hint && <span className={cn("ml-1.5 text-xs", active ? "text-white/70" : "text-muted")}>{o.hint}</span>}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

export function Checkbox({ checked, onChange, children, id }: { checked: boolean; onChange: (v: boolean) => void; children: React.ReactNode; id: string }) {
  return (
    <label htmlFor={id} className="flex cursor-pointer items-start gap-3 text-sm leading-relaxed text-ink">
      <input id={id} type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)}
        className="mt-0.5 h-5 w-5 flex-none cursor-pointer rounded-md border-line accent-[var(--blue)]" />
      <span>{children}</span>
    </label>
  );
}
