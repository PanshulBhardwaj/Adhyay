"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeft, ArrowRight, Clock, ListChecks } from "lucide-react";
import { useRouter } from "next/navigation";
import * as React from "react";
import { MathText } from "@/components/app/math-text";
import { useSession } from "@/components/app/session";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/form";
import { Alert, PageHeader, ProgressBar, Skeleton } from "@/components/ui/misc";
import { useToast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import type { Question } from "@/lib/types";
import { cn } from "@/lib/utils";

interface Attempt { id: string; questions: Question[]; answered_ids: string[] }
interface Draft { selected: string[]; value: string; confidence: number | null; ms: number; changes: number; saved: boolean }

const CONFIDENCE = [{ v: 1, l: "Guessing" }, { v: 2, l: "Unsure" }, { v: 3, l: "Fairly sure" }, { v: 4, l: "Sure" }, { v: 5, l: "Certain" }];

export default function AssessmentPage() {
  const { me, refresh } = useSession();
  const router = useRouter();
  const toast = useToast();
  const [attempt, setAttempt] = React.useState<Attempt | null>(null);
  const [started, setStarted] = React.useState(false);
  const [i, setI] = React.useState(0);
  const [dir, setDir] = React.useState(1);
  const [drafts, setDrafts] = React.useState<Record<string, Draft>>({});
  const [reviewing, setReviewing] = React.useState(false);
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const shownAt = React.useRef<number>(0); // set when each question is shown

  async function begin() {
    setBusy(true); setError(null);
    try {
      const a = await api<Attempt>("/assessments", { method: "POST" });
      setAttempt(a);
      const d: Record<string, Draft> = {};
      a.questions.forEach((q) => { d[q.id] = { selected: [], value: "", confidence: null, ms: 0, changes: 0, saved: a.answered_ids.includes(q.id) }; });
      setDrafts(d);
      const firstOpen = a.questions.findIndex((q) => !a.answered_ids.includes(q.id));
      setI(firstOpen === -1 ? 0 : firstOpen);
      setStarted(true);
      shownAt.current = Date.now();
    } catch (e) { setError(e instanceof Error ? e.message : "Could not start the assessment."); }
    finally { setBusy(false); }
  }

  const q = attempt?.questions[i];
  const d = q ? drafts[q.id] : undefined;

  function update(patch: Partial<Draft>) {
    if (!q) return;
    setDrafts((all) => ({ ...all, [q.id]: { ...all[q.id], ...patch, changes: all[q.id].changes + ("selected" in patch || "value" in patch ? 1 : 0), saved: false } }));
  }

  function canProceed(): boolean {
    if (!q || !d) return false;
    if (q.type === "study") return true;
    const answered = q.type === "numeric" ? d.value.trim() !== "" && Number.isFinite(Number(d.value)) : d.selected.length > 0;
    return answered && (!q.ask_confidence || d.confidence !== null);
  }

  async function saveCurrent(): Promise<boolean> {
    if (!q || !d || !attempt) return true;
    const elapsed = d.ms + (Date.now() - shownAt.current);
    if (d.saved && q.type !== "study") return true;
    const body: Record<string, unknown> = { time_taken_ms: Math.min(elapsed, 3_600_000), attempts: Math.max(1, Math.min(50, d.changes || 1)), confidence: d.confidence };
    if (q.type === "numeric") body.value = Number(d.value);
    else if (q.type === "study") body.acknowledged = true;
    else body.selected = d.selected;
    try {
      await api(`/assessments/${attempt.id}/responses/${q.id}`, { method: "PUT", json: body });
      setDrafts((all) => ({ ...all, [q.id]: { ...all[q.id], ms: elapsed, saved: true } }));
      return true;
    } catch (e) { toast("error", e instanceof Error ? e.message : "Could not save your answer."); return false; }
  }

  async function go(delta: number) {
    if (delta > 0 && !(await saveCurrent())) return;
    if (delta < 0 && q && d) setDrafts((all) => ({ ...all, [q.id]: { ...all[q.id], ms: d.ms + (Date.now() - shownAt.current) } }));
    setDir(delta);
    const next = i + delta;
    if (attempt && next >= attempt.questions.length) setReviewing(true);
    else setI(Math.max(0, next));
    shownAt.current = Date.now();
  }

  async function submit() {
    if (!attempt) return;
    setBusy(true); setError(null);
    try {
      await api(`/assessments/${attempt.id}/submit`, { method: "POST" });
      await refresh();
      toast("ok", "Your learning profile is ready.");
      router.push("/profile");
    } catch (e) { setError(e instanceof Error ? e.message : "Could not submit."); }
    finally { setBusy(false); }
  }

  if (!me) return <Skeleton className="h-80" />;

  if (!started) {
    return (
      <div className="mx-auto max-w-2xl">
        <PageHeader title="Diagnostic assessment" subtitle="This isn't an exam and it isn't a personality test. It looks at how you handle concepts, formulas, applying ideas, choosing approaches, unfamiliar problems and accuracy." />
        <Card>
          <CardBody className="space-y-5 text-[15px] leading-relaxed">
            <ul className="space-y-2.5">
              <li>• <b>17 short items</b> across Physics, Chemistry and Mathematics — about 20–25 minutes.</li>
              <li>• One item asks you to <b>study three results</b>; you'll be asked about them later. That's intentional.</li>
              <li>• After each answer, say <b>how confident</b> you are. Honest confidence makes the profile more accurate.</li>
              <li>• There's a suggested time per question, but <b>no penalty for taking longer</b> — speed alone is not scored.</li>
              <li>• Use pen and paper for working. Avoid calculators and notes.</li>
              <li>• You can go back, change answers and review everything before submitting.</li>
            </ul>
            <p className="text-sm text-muted">Results are a provisional educational profile, not a label. They update as you practise.</p>
            {error && <Alert tone="danger">{error}</Alert>}
            <Button size="lg" variant="accent" onClick={begin} loading={busy}>Begin <ArrowRight className="h-4 w-4" /></Button>
          </CardBody>
        </Card>
      </div>
    );
  }

  if (!attempt || !q || !d) return <Skeleton className="h-80" />;
  const total = attempt.questions.length;
  const done = Object.values(drafts).filter((x) => x.saved).length;

  if (reviewing) {
    const missing = attempt.questions.filter((x) => !drafts[x.id].saved);
    return (
      <div className="mx-auto max-w-2xl">
        <PageHeader title="Review before submitting" subtitle={`${done} of ${total} answered.`} />
        <Card>
          <CardBody className="space-y-5">
            <div className="grid grid-cols-6 gap-2 sm:grid-cols-9">
              {attempt.questions.map((x, idx) => (
                <button key={x.id} onClick={() => { setReviewing(false); setI(idx); shownAt.current = Date.now(); }}
                  className={cn("h-10 rounded-xl text-sm font-medium tabular-nums", drafts[x.id].saved ? "bg-ink text-white" : "border border-dashed border-black/20 text-muted")}
                  aria-label={`Question ${idx + 1}${drafts[x.id].saved ? " answered" : " not answered"}`}>{idx + 1}</button>
              ))}
            </div>
            {missing.length > 0 && <Alert>{missing.length} unanswered. You can still submit (at least 8 answers are needed), but more answers make the profile more reliable.</Alert>}
            {error && <Alert tone="danger">{error}</Alert>}
            <div className="flex gap-3">
              <Button variant="soft" onClick={() => { setReviewing(false); shownAt.current = Date.now(); }}><ArrowLeft className="h-4 w-4" /> Back</Button>
              <Button variant="accent" onClick={submit} loading={busy}><ListChecks className="h-4 w-4" /> Submit assessment</Button>
            </div>
          </CardBody>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-5 flex items-center gap-4">
        <span className="whitespace-nowrap text-sm tabular-nums text-muted">{i + 1} / {total}</span>
        <ProgressBar value={((i + (d.saved ? 1 : 0)) / total) * 100} label="Assessment progress" />
        <button onClick={() => setReviewing(true)} className="whitespace-nowrap text-sm text-muted hover:text-ink">Review</button>
      </div>
      <AnimatePresence mode="wait" custom={dir}>
        <motion.div key={q.id} custom={dir} initial={{ opacity: 0, x: dir * 28 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: dir * -28 }} transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}>
          <Card>
            <CardBody className="space-y-6">
              <div className="flex items-center justify-between text-xs uppercase tracking-wide text-muted">
                <span>{q.type === "study" ? "Study this" : q.subject}</span>
                <span className="flex items-center gap-1 normal-case tracking-normal"><Clock className="h-3.5 w-3.5" aria-hidden />Suggested ~{q.suggested_time_s < 60 ? `${q.suggested_time_s}s` : `${Math.round(q.suggested_time_s / 60)} min`}</span>
              </div>
              <div className="text-[17px] leading-relaxed"><MathText>{q.prompt}</MathText></div>

              {(q.type === "single" || q.type === "multi") && (
                <fieldset>
                  <legend className="mb-3 text-sm text-muted">{q.type === "multi" ? "Select all that apply" : "Choose one"}</legend>
                  <div className="grid gap-2.5">
                    {q.options.map((o) => {
                      const on = d.selected.includes(o.id);
                      return (
                        <motion.label key={o.id} whileTap={{ scale: 0.99 }} className={cn(
                          "flex cursor-pointer items-start gap-3 rounded-2xl border px-4 py-3.5 transition-colors has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-blue",
                          on ? "border-blue bg-blue-soft/60" : "border-line bg-white hover:border-black/20")}>
                          <input type={q.type === "multi" ? "checkbox" : "radio"} name={q.id} checked={on} className="sr-only"
                            onChange={() => update({ selected: q.type === "multi" ? (on ? d.selected.filter((s) => s !== o.id) : [...d.selected, o.id]) : [o.id] })} />
                          <span className={cn("mt-0.5 grid h-6 w-6 flex-none place-items-center rounded-full border text-xs font-semibold uppercase", on ? "border-blue bg-blue text-white" : "border-black/15 text-muted")}>{o.id}</span>
                          <MathText inline className="text-[15px]">{o.text}</MathText>
                        </motion.label>
                      );
                    })}
                  </div>
                </fieldset>
              )}

              {q.type === "numeric" && (
                <div className="max-w-xs">
                  <Label htmlFor="num">Your answer{q.unit ? ` (${q.unit})` : ""}</Label>
                  <Input id="num" inputMode="decimal" value={d.value} onChange={(e) => update({ value: e.target.value.replace(/[^0-9.eE+-]/g, "").slice(0, 24) })}
                    aria-invalid={d.value !== "" && !Number.isFinite(Number(d.value))} placeholder="e.g. 2.5" />
                </div>
              )}

              {q.ask_confidence && (
                <fieldset>
                  <legend className="mb-2 text-sm font-medium">How confident are you?</legend>
                  <div className="flex flex-wrap gap-2">
                    {CONFIDENCE.map((c) => (
                      <label key={c.v} className={cn("cursor-pointer rounded-full border px-3.5 py-1.5 text-sm transition-colors has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-blue",
                        d.confidence === c.v ? "border-ink bg-ink text-white" : "border-line bg-white hover:border-black/20")}>
                        <input type="radio" name={`conf-${q.id}`} className="sr-only" checked={d.confidence === c.v} onChange={() => setDrafts((all) => ({ ...all, [q.id]: { ...all[q.id], confidence: c.v, saved: false } }))} />
                        {c.l}
                      </label>
                    ))}
                  </div>
                </fieldset>
              )}

              <div className="flex items-center justify-between border-t border-line pt-5">
                <Button variant="ghost" onClick={() => go(-1)} disabled={i === 0}><ArrowLeft className="h-4 w-4" /> Back</Button>
                <Button variant={i === total - 1 ? "accent" : "primary"} onClick={() => go(1)} disabled={!canProceed()}>
                  {q.type === "study" ? "I've studied these" : i === total - 1 ? "Review answers" : "Next"} <ArrowRight className="h-4 w-4" />
                </Button>
              </div>
            </CardBody>
          </Card>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
