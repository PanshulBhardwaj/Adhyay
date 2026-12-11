"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { AnimatePresence, motion } from "framer-motion";
import { FilePlus2, Lightbulb, Sparkles, X } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/misc";
import { api } from "@/lib/api";
import type { Profile } from "@/lib/types";
import { cn } from "@/lib/utils";

interface Explanation { summary: string; focus_explanation: string; strengths_explanation: string; source: string }

/** Compact study-assistant entry point. It offers concrete, working actions grounded in the student's own
 *  data. (Open-ended live tutoring is out of MVP scope, so it isn't offered here.) */
export function AssistantPanel({ open, onOpenChange }: { open: boolean; onOpenChange: (v: boolean) => void }) {
  const [busy, setBusy] = React.useState(false);
  const [out, setOut] = React.useState<Explanation | null>(null);
  const [err, setErr] = React.useState<string | null>(null);

  async function explain() {
    setBusy(true); setErr(null);
    try {
      const p = await api<Profile>("/profiles/current");
      setOut(await api<Explanation>(`/profiles/${p.id}/explain`, { method: "POST" }));
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Could not explain your profile.");
    } finally { setBusy(false); }
  }

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <AnimatePresence>
        {open && (
          <Dialog.Portal forceMount>
            <Dialog.Overlay asChild><motion.div className="fixed inset-0 z-40 bg-black/10 backdrop-blur-[2px]" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} /></Dialog.Overlay>
            <Dialog.Content asChild>
              <motion.div initial={{ opacity: 0, x: -16, scale: 0.98 }} animate={{ opacity: 1, x: 0, scale: 1 }} exit={{ opacity: 0, x: -12 }}
                className="fixed bottom-4 left-4 right-4 z-50 max-h-[80vh] overflow-y-auto rounded-[28px] border border-line bg-shell p-6 shadow-[var(--shadow-shell)] sm:left-28 sm:right-auto sm:w-[420px]">
                <div className="mb-4 flex items-center justify-between">
                  <Dialog.Title className="flex items-center gap-2 text-lg font-medium"><span className="ai-orb h-6 w-6 rounded-full" aria-hidden />Study assistant</Dialog.Title>
                  <Dialog.Close aria-label="Close" className="rounded-full p-1.5 text-muted hover:bg-black/5 hover:text-ink"><X className="h-4 w-4" /></Dialog.Close>
                </div>
                <Dialog.Description className="mb-4 text-sm text-muted">Quick help based on your own assessment and documents.</Dialog.Description>
                <div className="grid gap-2">
                  <button onClick={explain} disabled={busy} className="flex items-center gap-3 rounded-2xl border border-line bg-card px-4 py-3 text-left text-sm hover:bg-white disabled:opacity-60">
                    <Lightbulb className="h-4 w-4 text-blue" aria-hidden />{busy ? "Explaining…" : "Explain my learning profile in plain words"}
                  </button>
                  <Link href="/generate" onClick={() => onOpenChange(false)} className="flex items-center gap-3 rounded-2xl border border-line bg-card px-4 py-3 text-sm hover:bg-white">
                    <FilePlus2 className="h-4 w-4 text-blue" aria-hidden />Turn a chapter PDF into a personalised study document
                  </Link>
                  <Link href="/practice" onClick={() => onOpenChange(false)} className="flex items-center gap-3 rounded-2xl border border-line bg-card px-4 py-3 text-sm hover:bg-white">
                    <Sparkles className="h-4 w-4 text-blue" aria-hidden />Practise your generated questions
                  </Link>
                </div>
                <div aria-live="polite" className="mt-4 space-y-3">
                  {err && <Alert tone="danger">{err}</Alert>}
                  {out && (
                    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="space-y-2 rounded-2xl bg-card p-4 text-sm leading-relaxed">
                      <p>{out.summary}</p><p>{out.focus_explanation}</p><p>{out.strengths_explanation}</p>
                      <p className="text-xs text-muted">Scores and focus areas come from the scoring engine; {out.source === "llm" ? "this wording was written by AI." : "this summary was generated from your scores."}</p>
                    </motion.div>
                  )}
                </div>
                <Button variant="ghost" size="sm" className="mt-2" onClick={() => onOpenChange(false)}>Close</Button>
              </motion.div>
            </Dialog.Content>
          </Dialog.Portal>
        )}
      </AnimatePresence>
    </Dialog.Root>
  );
}

export function AssistantOrb({ className }: { className?: string }) {
  const [open, setOpen] = React.useState(false);
  return (
    <>
      <motion.button onClick={() => setOpen(true)} aria-label="Open study assistant" aria-haspopup="dialog"
        className={cn("ai-orb grid h-14 w-14 place-items-center rounded-full text-[15px] font-semibold text-white", className)}
        whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}
        animate={open ? { scale: 0.95 } : { boxShadow: ["0 0 0 6px rgba(34,195,255,0.10), 0 12px 32px -6px rgba(26,43,255,0.5)", "0 0 0 10px rgba(34,195,255,0.16), 0 12px 32px -6px rgba(26,43,255,0.6)", "0 0 0 6px rgba(34,195,255,0.10), 0 12px 32px -6px rgba(26,43,255,0.5)"] }}
        transition={{ duration: 4, repeat: 2, ease: "easeInOut" }}>
        AI
      </motion.button>
      <AssistantPanel open={open} onOpenChange={setOpen} />
    </>
  );
}
