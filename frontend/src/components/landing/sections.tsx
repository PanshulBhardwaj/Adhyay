"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, ClipboardCheck, FileDown, Radar as RadarIcon, Sparkles, UploadCloud } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { RadarChart } from "@/components/app/radar-chart";
import type { Dim } from "@/lib/types";

export function Hero() {
  return (
    <section className="mx-auto max-w-4xl pb-14 pt-16 text-center sm:pt-24">
      <motion.p initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mx-auto mb-6 inline-flex items-center gap-2 rounded-full border border-line bg-card px-3 py-1 text-sm text-muted">
        <span className="ai-orb h-3 w-3 rounded-full" aria-hidden />For JEE Main &amp; Advanced · Physics, Chemistry, Maths
      </motion.p>
      <motion.h1 initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }}
        className="font-serif text-[44px] font-semibold leading-[1.05] tracking-[-0.025em] sm:text-[68px]">
        Same syllabus.<br /><span className="text-muted">Different teaching.</span>
      </motion.h1>
      <motion.p initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="mx-auto mt-6 max-w-2xl text-[18px] leading-relaxed text-muted">
        A short diagnostic finds where you actually get stuck. Then upload any chapter PDF and get it back as a study document that teaches it your way — with verified JEE practice.
      </motion.p>
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }} className="mt-9 flex flex-wrap justify-center gap-3">
        <Link href="/signup" className="inline-flex h-12 items-center gap-2 rounded-full bg-ink px-7 text-[15px] font-medium text-white hover:bg-black">Start assessment <ArrowRight className="h-4 w-4" aria-hidden /></Link>
        <a href="#how-it-works" className="inline-flex h-12 items-center rounded-full bg-track/70 px-7 text-[15px] font-medium hover:bg-track">Learn how it works</a>
      </motion.div>
    </section>
  );
}

const EXAMPLES: Record<"a" | "b", { label: string; scores: Record<Dim, number>; focus: Dim[]; plan: string[] }> = {
  a: { label: "Student A", scores: { D1: 78, D2: 36, D3: 70, D4: 66, D5: 58, D6: 72 }, focus: ["D2"],
    plan: ["Formula recall tables up front", "Commonly confused formulas side by side", "24 flashcards + retrieval prompts", "Spaced revision schedule"] },
  b: { label: "Student B", scores: { D1: 38, D2: 80, D3: 52, D4: 64, D5: 55, D6: 74 }, focus: ["D1", "D3"],
    plan: ["Physical intuition before equations", "Linear ↔ rotational comparison tables", "Conceptual checks before numericals", "Worked example → changed condition"] },
};

/** Interactive preview: same Rotational Motion PDF, two illustrative profiles (example values, not user data). */
export function Preview() {
  const [who, setWho] = React.useState<"a" | "b">("a");
  const ex = EXAMPLES[who];
  return (
    <section aria-label="Product preview" className="mx-auto max-w-6xl">
      <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2, duration: 0.6 }}
        className="rounded-[var(--radius-shell)] bg-shell p-4 shadow-[var(--shadow-shell)] sm:p-8">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3 px-2">
          <p className="text-sm text-muted">Illustrative example · same Rotational Motion PDF, two students</p>
          <div role="tablist" aria-label="Example student" className="flex rounded-full bg-card-tint p-1">
            {(["a", "b"] as const).map((k) => (
              <button key={k} role="tab" aria-selected={who === k} onClick={() => setWho(k)} className="relative rounded-full px-4 py-1.5 text-sm font-medium">
                {who === k && <motion.span layoutId="preview-tab" className="absolute inset-0 rounded-full bg-ink" />}
                <span className={`relative ${who === k ? "text-white" : "text-ink"}`}>{EXAMPLES[k].label}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="grid gap-4 md:grid-cols-[1.1fr_1fr]">
          <div className="rounded-[var(--radius-card)] border border-line bg-card p-6">
            <p className="border-b border-line pb-4 text-[19px] font-medium">Learning profile</p>
            <AnimatePresence mode="wait"><motion.div key={who} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}><RadarChart scores={ex.scores} size={320} highlight={ex.focus} /></motion.div></AnimatePresence>
          </div>
          <div className="rounded-[var(--radius-card)] border border-line bg-card p-6">
            <p className="border-b border-line pb-4 text-[19px] font-medium">How their PDF teaches it</p>
            <AnimatePresence mode="wait">
              <motion.ul key={who} initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -10 }} className="mt-5 space-y-3">
                {ex.plan.map((p, k) => (
                  <li key={p} className="flex items-center gap-3 rounded-2xl bg-card-tint px-4 py-3 text-[15px]"><span className="grid h-6 w-6 place-items-center rounded-full bg-ink text-xs text-white">{k + 1}</span>{p}</li>
                ))}
              </motion.ul>
            </AnimatePresence>
            <p className="mt-5 text-sm text-muted">The physics stays identical. The order, depth, examples and practice change.</p>
          </div>
        </div>
      </motion.div>
    </section>
  );
}

const STEPS = [
  { icon: ClipboardCheck, title: "Take the diagnostic", body: "About 15 short tasks across six dimensions — concepts, memory, application, approach selection, advanced reasoning and accuracy." },
  { icon: RadarIcon, title: "See your profile", body: "Transparent scores, your main focus areas, strengths and the techniques that suit you — with the evidence behind them." },
  { icon: UploadCloud, title: "Upload a chapter", body: "Choose subject, chapter and exam target, then upload your module, textbook chapter or notes as a PDF." },
  { icon: Sparkles, title: "We rebuild it for you", body: "Your chapter's structure is kept; explanations, examples and practice are adapted to your profile and checked for correctness." },
  { icon: FileDown, title: "Download & practise", body: "Get a clean PDF with labelled sources, verified JEE Main and Advanced questions, a revision sheet and self-assessment." },
];

export function Workflow() {
  return (
    <section id="how-it-works" aria-labelledby="hiw" className="mx-auto max-w-5xl scroll-mt-10 py-10">
      <h2 id="hiw" className="font-serif text-[34px] font-semibold tracking-[-0.015em] sm:text-[42px]">How it works</h2>
      <ol className="mt-10 grid gap-4 md:grid-cols-5">
        {STEPS.map((s, i) => (
          <motion.li key={s.title} initial={{ opacity: 0, y: 14 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-60px" }} transition={{ delay: i * 0.06 }}
            className="rounded-[24px] border border-line bg-card p-5 shadow-[var(--shadow-card)]">
            <span className="grid h-10 w-10 place-items-center rounded-2xl bg-card-tint"><s.icon className="h-5 w-5" aria-hidden /></span>
            <p className="mt-4 text-xs font-medium text-muted">Step {i + 1}</p>
            <p className="mt-1 font-medium">{s.title}</p>
            <p className="mt-2 text-sm leading-relaxed text-muted">{s.body}</p>
          </motion.li>
        ))}
      </ol>
    </section>
  );
}
