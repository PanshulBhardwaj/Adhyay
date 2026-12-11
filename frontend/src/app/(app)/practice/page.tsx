"use client";

import { AnimatePresence, motion } from "framer-motion";
import { CheckCircle2, Target, XCircle } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import * as React from "react";
import { MathText } from "@/components/app/math-text";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Input } from "@/components/ui/form";
import { Badge, EmptyState, PageHeader, Skeleton } from "@/components/ui/misc";
import { api } from "@/lib/api";
import type { PracticeQuestion } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

interface Result { correct: boolean; answer: { correct_options: string[]; numeric_answer: number | null; answer_unit: string }; solution: string; validation_status: string }
const TYPE: Record<string, string> = { mcq_single: "Single correct", numerical_value: "Numerical value", multi_correct: "One or more correct", multi_concept: "Multi-concept" };

function QuestionCard({ q }: { q: PracticeQuestion }) {
  const [sel, setSel] = React.useState<string[]>([]);
  const [val, setVal] = React.useState("");
  const [res, setRes] = React.useState<Result | null>(null);
  const [busy, setBusy] = React.useState(false);
  const start = React.useRef(0);
  React.useEffect(() => { start.current = Date.now(); }, []);
  const multi = q.question_type === "multi_correct";

  async function check() {
    setBusy(true);
    try {
      setRes(await api<Result>(`/practice/questions/${q.id}/answer`, { method: "POST", json: q.options.length ? { selected: sel, time_taken_ms: Date.now() - start.current } : { value: Number(val), time_taken_ms: Date.now() - start.current } }));
    } finally { setBusy(false); }
  }

  return (
    <Card>
      <CardBody className="space-y-4">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <Badge tone="blue">{q.exam_category === "main" ? "JEE Main" : "JEE Advanced"}</Badge><Badge>{TYPE[q.question_type]}</Badge><Badge tone="outline">{q.difficulty}</Badge>
          <span className="text-muted">{q.chapter} · {q.concept_tested}</span>
          <span className="ml-auto text-faint">AI-generated practice</span>
        </div>
        <MathText className="text-[16px]">{q.question}</MathText>
        {q.options.length > 0 ? (
          <div className="grid gap-2 sm:grid-cols-2">
            {q.options.map((o) => {
              const on = sel.includes(o.id);
              const isKey = res?.answer.correct_options.includes(o.id);
              return (
                <button key={o.id} disabled={!!res} onClick={() => setSel(multi ? (on ? sel.filter((s) => s !== o.id) : [...sel, o.id]) : [o.id])} aria-pressed={on}
                  className={cn("flex items-start gap-3 rounded-2xl border px-4 py-3 text-left transition-colors",
                    res ? (isKey ? "border-ok bg-ok-soft" : on ? "border-danger bg-danger-soft" : "border-line bg-white") : on ? "border-blue bg-blue-soft/60" : "border-line bg-white hover:border-black/20")}>
                  <span className="font-semibold">({o.id})</span><MathText inline>{o.text}</MathText>
                </button>
              );
            })}
          </div>
        ) : (
          <div className="flex max-w-xs items-center gap-2"><Input inputMode="decimal" aria-label="Your answer" value={val} disabled={!!res} onChange={(e) => setVal(e.target.value.replace(/[^0-9.eE+-]/g, ""))} />{q.answer_unit && <span className="text-sm text-muted">{q.answer_unit}</span>}</div>
        )}
        {!res ? <Button onClick={check} loading={busy} disabled={q.options.length ? sel.length === 0 : !Number.isFinite(Number(val)) || val === ""}>Check answer</Button> : (
          <AnimatePresence>
            <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="space-y-3 rounded-2xl bg-card-tint p-4" aria-live="polite">
              <p className={cn("flex items-center gap-2 font-medium", res.correct ? "text-ok" : "text-danger")}>
                {res.correct ? <CheckCircle2 className="h-5 w-5" aria-hidden /> : <XCircle className="h-5 w-5" aria-hidden />}
                {res.correct ? "Correct" : `Not quite — answer: ${res.answer.correct_options.length ? res.answer.correct_options.join(", ") : `${res.answer.numeric_answer} ${res.answer.answer_unit}`}`}
              </p>
              <MathText className="text-sm">{res.solution.split("\n").map((s, k) => `${k + 1}. ${s}`).join("\n\n")}</MathText>
              <p className="text-xs text-muted">{res.validation_status === "verified_symbolic" ? "Answer key verified by calculation." : "Answer key verified by an independent re-solve."}</p>
            </motion.div>
          </AnimatePresence>
        )}
      </CardBody>
    </Card>
  );
}

function PracticeInner() {
  const params = useSearchParams();
  const doc = params.get("document");
  const { data, loading } = useApi<PracticeQuestion[]>(`/practice/questions${doc ? `?document_id=${doc}` : ""}`);
  const [onlyNew, setOnlyNew] = React.useState(false);
  const rows = (data ?? []).filter((q) => !onlyNew || !q.attempted);
  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title="Practice" subtitle="Questions generated for you in your study documents. Every answer key passed our correctness checks."
        action={<label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={onlyNew} onChange={(e) => setOnlyNew(e.target.checked)} className="accent-[var(--blue)]" />Unattempted only</label>} />
      {loading ? <Skeleton className="h-64" /> : rows.length === 0 ? (
        <Card><EmptyState icon={<Target className="h-5 w-5" />} title="No practice questions yet" body="Generate a study document and its verified practice questions will appear here." action={<Button asChild variant="accent"><Link href="/generate">Generate a study PDF</Link></Button>} /></Card>
      ) : <div className="space-y-4">{rows.map((q) => <QuestionCard key={q.id} q={q} />)}</div>}
    </div>
  );
}

export default function PracticePage() {
  return <React.Suspense><PracticeInner /></React.Suspense>;
}
