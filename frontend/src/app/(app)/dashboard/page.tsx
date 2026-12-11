"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Check, ChevronDown, ClipboardCheck, FileText, Sparkles, Target } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { AssistantPanel } from "@/components/app/assistant";
import { RadarChart } from "@/components/app/radar-chart";
import { useSession } from "@/components/app/session";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Badge, EmptyState, ProgressBar, Skeleton } from "@/components/ui/misc";
import { DIM_ORDER, DIM_SHORT, type Dim, type Profile, type Recommendation } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn, formatDate } from "@/lib/utils";

interface Summary {
  profile: Profile | null;
  profile_change_since_previous: Record<Dim, number> | null;
  practice: { period_days: number; answered: number; accuracy: number | null };
  chapter_mastery: { subject: string; chapter: string; attempted: number; correct: number; accuracy: number }[];
  recent_assessments: { id: string; title: string; status: string; started_at: string; completed_at: string | null }[];
  recent_documents: { id: string; title: string; status: string; created_at: string }[];
  active_days: string[];
  recommended: null | { focus_dimension: Dim | null; focus_name: string | null; chapter: Summary["chapter_mastery"][number] | null; technique: Recommendation | null };
}

const PERIODS = [{ d: 30, label: "Last 30 days" }, { d: 90, label: "Last 90 days" }, { d: 365, label: "Last 12 months" }];

function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4 py-3">
      <span className="text-[15px] text-ink">{label}</span>
      <span className="flex items-center gap-4"><span className="h-5 w-px bg-line" aria-hidden /><span className="min-w-[64px] text-right text-[15px] font-semibold tabular-nums">{value}</span></span>
    </div>
  );
}

export default function DashboardPage() {
  const { me } = useSession();
  const [period, setPeriod] = React.useState(90);
  const { data, loading, error } = useApi<Summary>(me?.processing_allowed ? `/dashboard/summary?period_days=${period}` : null);
  const [assistant, setAssistant] = React.useState(false);

  if (error) return <Card className="p-8 text-sm text-danger" role="alert">{error.message}</Card>;
  const p = data?.profile;
  const avg = p ? Math.round(DIM_ORDER.reduce((s, d) => s + p.dimension_scores[d], 0) / 6) : null;
  const change = data?.profile_change_since_previous ? Math.round(DIM_ORDER.reduce((s, d) => s + data.profile_change_since_previous![d], 0) / 6) : null;

  return (
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1.6fr)_minmax(320px,1fr)]">
      {/* Card 1 + 2 — Preparation overview with learning-profile radar */}
      <Card className="xl:row-span-1">
        <CardHeader title="JEE Preparation Overview" action={
          <label className="relative flex items-center text-[15px] text-muted">
            <span className="sr-only">Period</span>
            <select value={period} onChange={(e) => setPeriod(Number(e.target.value))} className="cursor-pointer appearance-none bg-transparent pr-6 text-right focus:outline-none">
              {PERIODS.map((x) => <option key={x.d} value={x.d}>{x.label}</option>)}
            </select>
            <ChevronDown className="pointer-events-none absolute right-0 h-4 w-4" aria-hidden />
          </label>} />
        <CardBody className="grid items-center gap-8 lg:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)]">
          {loading && !data ? <div className="space-y-4"><Skeleton className="h-16 w-48" /><Skeleton className="h-36" /></div> : !p ? (
            <div className="lg:col-span-2">
              <EmptyState icon={<ClipboardCheck className="h-5 w-5" />} title="Start with the diagnostic assessment"
                body="About 15 short questions across six dimensions. Your profile, radar chart and recommendations appear here afterwards."
                action={<Button asChild variant="accent"><Link href="/assessment">Start assessment <ArrowRight className="h-4 w-4" /></Link></Button>} />
            </div>
          ) : (
            <>
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-[15px] text-muted">Profile average</span>
                  {change !== null && change !== 0 && <Badge tone={change > 0 ? "lime" : "neutral"} className="text-sm">{change > 0 ? "+" : ""}{change} vs v{p.version - 1}</Badge>}
                </div>
                <p className="mt-2 flex items-baseline gap-2"><span className="text-[52px] font-medium leading-none tracking-[-0.03em] tabular-nums">{avg}</span><span className="text-xl font-medium">/ 100</span></p>
                <div className="mt-6 divide-y divide-transparent">
                  <AnimatePresence mode="wait">
                    <motion.div key={period} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.2 }}>
                      <Stat label="Practice questions answered" value={data!.practice.answered} />
                      <Stat label="Practice accuracy" value={data!.practice.accuracy === null ? "—" : `${data!.practice.accuracy}%`} />
                      <Stat label="Chapters practised" value={data!.chapter_mastery.length} />
                    </motion.div>
                  </AnimatePresence>
                </div>
                <div className="mt-5 flex items-center gap-3 rounded-2xl bg-card-tint px-3 py-2.5 text-[15px]">
                  <span className="grid h-7 w-7 place-items-center rounded-lg bg-ink text-white"><Check className="h-4 w-4" aria-hidden /></span>
                  <span>Profile v{p.version} · {formatDate(p.created_at)}<span className="block text-xs text-muted">{p.assessment_confidence} evidence · provisional</span></span>
                </div>
              </div>
              <div>
                <RadarChart scores={p.dimension_scores} highlight={[p.primary_focus, p.secondary_focus].filter(Boolean) as Dim[]} />
                <p className="mt-2 text-center text-xs text-muted">Provisional profile from your assessment — <Link className="underline underline-offset-2" href="/profile">see evidence</Link></p>
              </div>
            </>
          )}
        </CardBody>
      </Card>

      {/* Card 3 — Recommended study areas */}
      <Card delay={0.06}>
        <CardHeader title="Recommended Study Areas" />
        <CardBody>
          {loading && !data ? <Skeleton className="h-40" /> : !data?.recommended ? (
            <EmptyState icon={<Sparkles className="h-5 w-5" />} title="No recommendations yet" body="Recommendations come from your assessment results." />
          ) : (
            <div className="space-y-4">
              <div className="rounded-[22px] bg-gradient-to-br from-[#e8f7ff] to-[#eceeff] p-5">
                <p className="text-xs font-medium uppercase tracking-wide text-blue">Priority focus</p>
                <p className="mt-1 text-lg font-medium">{data.recommended.focus_name ?? "No single weak area yet"}</p>
                {data.recommended.chapter && <p className="mt-1 text-sm text-muted">Lowest practice accuracy: {data.recommended.chapter.chapter} ({data.recommended.chapter.accuracy}%)</p>}
              </div>
              {data.recommended.technique && (
                <div>
                  <p className="text-sm font-medium">{data.recommended.technique.technique}</p>
                  <p className="mt-1 text-sm text-muted">{data.recommended.technique.how}</p>
                  <p className="mt-2 text-xs text-faint">Why: {data.recommended.technique.why}</p>
                </div>
              )}
              <div className="flex flex-wrap gap-2 pt-1">
                <Button asChild variant="primary" size="sm"><Link href="/generate">Generate a study PDF</Link></Button>
                <Button asChild variant="soft" size="sm"><Link href="/practice">Practise</Link></Button>
              </div>
            </div>
          )}
        </CardBody>
      </Card>

      {/* Card 4 — Recent assessments and practice */}
      <Card delay={0.1}>
        <CardHeader title="Recent Assessments & Documents" action={<Link href="/history" className="text-[15px] text-muted hover:text-ink">See all</Link>} />
        <CardBody className="pt-2">
          {loading && !data ? <Skeleton className="h-48" /> : (data && data.recent_assessments.length + data.recent_documents.length > 0) ? (
            <ul className="divide-y divide-line">
              {data.recent_assessments.slice(0, 3).map((a) => (
                <li key={a.id} className="grid grid-cols-[auto_1fr_auto] items-center gap-4 py-4 sm:grid-cols-[auto_1.4fr_1fr_auto]">
                  <span className="grid h-11 w-11 place-items-center rounded-full bg-card-tint"><ClipboardCheck className="h-5 w-5 text-muted" aria-hidden /></span>
                  <span className="font-medium">{a.title}</span>
                  <span className="hidden text-[15px] text-muted sm:block">{a.status === "completed" ? "Completed" : "In progress"}</span>
                  <span className="text-[15px] tabular-nums text-muted">{formatDate(a.completed_at ?? a.started_at)}</span>
                </li>
              ))}
              {data.recent_documents.slice(0, 3).map((d) => (
                <li key={d.id}>
                  <Link href={`/documents/${d.id}`} className="grid grid-cols-[auto_1fr_auto] items-center gap-4 py-4 hover:opacity-80 sm:grid-cols-[auto_1.4fr_1fr_auto]">
                    <span className="grid h-11 w-11 place-items-center rounded-full bg-blue-soft"><FileText className="h-5 w-5 text-blue" aria-hidden /></span>
                    <span className="truncate font-medium">{d.title}</span>
                    <span className="hidden text-[15px] text-muted sm:block">{d.status === "ready" ? "Ready" : d.status === "failed" ? "Failed" : "Generating"}</span>
                    <span className="text-[15px] tabular-nums text-muted">{formatDate(d.created_at)}</span>
                  </Link>
                </li>
              ))}
            </ul>
          ) : <EmptyState title="Nothing here yet" body="Your assessments and generated documents will be listed here." />}
        </CardBody>
      </Card>

      {/* Card 5 — Chapter mastery (from real practice answers) + Card 6 assistant entry */}
      <div className="grid gap-5">
        <Card delay={0.14}>
          <CardHeader title="Chapter Mastery" />
          <CardBody>
            {loading && !data ? <Skeleton className="h-32" /> : data && data.chapter_mastery.length > 0 ? (
              <ul className="space-y-4">
                {data.chapter_mastery.slice(0, 5).map((m) => (
                  <li key={m.subject + m.chapter} className="grid grid-cols-[1fr_96px_48px] items-center gap-3">
                    <span className="truncate text-[15px] font-medium">{m.chapter}<span className="block text-xs font-normal text-muted">{m.correct}/{m.attempted} correct</span></span>
                    <ProgressBar value={m.accuracy} label={`${m.chapter} accuracy`} />
                    <span className="text-right text-[15px] tabular-nums">{Math.round(m.accuracy)}%</span>
                  </li>
                ))}
              </ul>
            ) : <EmptyState icon={<Target className="h-5 w-5" />} title="No practice yet" body="Mastery is measured from the practice questions you answer — nothing is estimated." />}
            {data && data.active_days.length > 0 && <p className="mt-5 border-t border-line pt-4 text-sm text-muted"><b className="font-semibold text-ink">{data.active_days.length}</b> {data.active_days.length === 1 ? "day" : "days"} with recorded study activity</p>}
          </CardBody>
        </Card>
        <motion.button onClick={() => setAssistant(true)} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.18 }}
          className={cn("flex items-center gap-4 rounded-[var(--radius-card)] border border-line bg-card/90 p-5 text-left shadow-[var(--shadow-card)] hover:bg-white")}>
          <span className="ai-orb h-11 w-11 flex-none rounded-full" aria-hidden />
          <span><span className="block font-medium">Study assistant</span><span className="block text-sm text-muted">Explain my profile, plan what to study next</span></span>
          <ArrowRight className="ml-auto h-4 w-4 text-muted" aria-hidden />
        </motion.button>
        <AssistantPanel open={assistant} onOpenChange={setAssistant} />
      </div>

      {p && (
        <Card delay={0.2} className="xl:col-span-2">
          <CardHeader title="Your six dimensions" as="h3" />
          <CardBody className="grid gap-x-10 gap-y-4 sm:grid-cols-2 lg:grid-cols-3">
            {DIM_ORDER.map((d) => (
              <div key={d}>
                <div className="mb-1.5 flex justify-between text-sm"><span className={cn(d === p.primary_focus && "font-semibold")}>{DIM_SHORT[d]}{d === p.primary_focus && " · focus"}</span><span className="tabular-nums text-muted">{Math.round(p.dimension_scores[d])}</span></div>
                <ProgressBar value={p.dimension_scores[d]} label={DIM_SHORT[d]} />
              </div>
            ))}
          </CardBody>
        </Card>
      )}
    </div>
  );
}
