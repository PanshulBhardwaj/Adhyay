"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, ClipboardCheck, Info } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { RadarChart } from "@/components/app/radar-chart";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Badge, EmptyState, PageHeader, ProgressBar, Skeleton } from "@/components/ui/misc";
import { DIM_HELP, DIM_ORDER, DIM_SHORT, type Dim, type Profile } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn, formatDate } from "@/lib/utils";

export default function ProfilePage() {
  const versions = useApi<Profile[]>("/profiles");
  const [selected, setSelected] = React.useState<string | null>(null);
  const id = selected ?? versions.data?.[0]?.id ?? null;
  const { data: p, loading } = useApi<Profile>(id ? `/profiles/${id}` : null);
  const [open, setOpen] = React.useState<Dim | null>(null);

  if (versions.loading) return <Skeleton className="h-96" />;
  if (!versions.data?.length) {
    return (
      <Card className="mx-auto max-w-xl">
        <EmptyState icon={<ClipboardCheck className="h-5 w-5" />} title="No learning profile yet" body="Complete the diagnostic assessment to see your six-dimension profile."
          action={<Button asChild variant="accent"><Link href="/assessment">Start assessment</Link></Button>} />
      </Card>
    );
  }

  return (
    <div>
      <PageHeader title="My learning profile" subtitle={p?.disclaimer}
        action={
          <div className="flex items-center gap-2">
            <label htmlFor="ver" className="text-sm text-muted">Version</label>
            <select id="ver" value={id ?? ""} onChange={(e) => setSelected(e.target.value)} className="h-9 rounded-full border border-line bg-white px-3 text-sm">
              {versions.data.map((v) => <option key={v.id} value={v.id}>v{v.version} · {formatDate(v.created_at)}</option>)}
            </select>
            <Button asChild variant="soft" size="sm"><Link href="/assessment">Retake</Link></Button>
          </div>} />
      {loading || !p ? <Skeleton className="h-96" /> : (
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
          <Card className="lg:sticky lg:top-6">
            <CardHeader title="Six-dimension profile" action={<Badge tone="outline">{p.assessment_confidence} evidence</Badge>} />
            <CardBody>
              <RadarChart scores={p.dimension_scores} highlight={[p.primary_focus, p.secondary_focus].filter(Boolean) as Dim[]} />
              <dl className="mt-6 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-2xl bg-card-tint p-4"><dt className="text-muted">Primary focus</dt><dd className="mt-1 font-medium">{p.primary_focus ? p.dimension_names[p.primary_focus] : "None identified yet"}</dd></div>
                <div className="rounded-2xl bg-card-tint p-4"><dt className="text-muted">Secondary focus</dt><dd className="mt-1 font-medium">{p.secondary_focus ? p.dimension_names[p.secondary_focus] : "—"}</dd></div>
                <div className="col-span-2 rounded-2xl bg-card-tint p-4"><dt className="text-muted">Strengths</dt><dd className="mt-1 font-medium">{p.strengths.length ? p.strengths.map((s) => p.dimension_names[s]).join(", ") : "None stood out clearly in this assessment"}</dd></div>
              </dl>
              {p.evidence?.observations?.length ? (
                <ul className="mt-4 space-y-2 text-sm text-muted">{p.evidence.observations.map((o) => <li key={o} className="flex gap-2"><Info className="mt-0.5 h-4 w-4 flex-none" aria-hidden />{o}</li>)}</ul>
              ) : null}
            </CardBody>
          </Card>

          <div className="grid gap-5">
            <Card delay={0.05}>
              <CardHeader title="Recommended techniques" />
              <CardBody className="space-y-4">
                {p.recommendations.map((r, k) => (
                  <div key={k} className="rounded-2xl border border-line bg-white p-4">
                    <div className="flex items-center justify-between gap-3"><p className="font-medium">{r.technique}</p>
                      <Badge tone={r.priority === "primary" ? "blue" : r.priority === "strength" ? "lime" : "neutral"}>{r.priority === "strength" ? "strength" : DIM_SHORT[r.dimension]}</Badge></div>
                    <p className="mt-1.5 text-sm">{r.how}</p>
                    <p className="mt-2 text-xs text-muted">Why this was recommended: {r.why}</p>
                  </div>
                ))}
              </CardBody>
            </Card>

            <Card delay={0.1}>
              <CardHeader title="Assessment evidence" />
              <CardBody className="space-y-2 pt-3">
                <p className="pb-2 text-sm text-muted">Scores are computed by a transparent rule-based engine — not by AI. Each answer adds weighted evidence to one or more dimensions; one wrong answer is never enough to mark a focus area.</p>
                {DIM_ORDER.map((d) => {
                  const ev = p.evidence?.dimensions?.[d];
                  const isOpen = open === d;
                  return (
                    <div key={d} className="rounded-2xl border border-line bg-white">
                      <button onClick={() => setOpen(isOpen ? null : d)} aria-expanded={isOpen} className="flex w-full items-center gap-4 px-4 py-3 text-left">
                        <span className="w-40 flex-none text-sm font-medium">{DIM_SHORT[d]}</span>
                        <ProgressBar value={p.dimension_scores[d]} label={DIM_SHORT[d]} />
                        <span className="w-8 text-right text-sm tabular-nums">{Math.round(p.dimension_scores[d])}</span>
                        <ChevronDown className={cn("h-4 w-4 flex-none text-muted transition-transform", isOpen && "rotate-180")} aria-hidden />
                      </button>
                      <AnimatePresence initial={false}>
                        {isOpen && (
                          <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} className="overflow-hidden">
                            <div className="space-y-2 px-4 pb-4 text-sm">
                              <p className="text-muted">{DIM_HELP[d]} Evidence weight {ev?.evidence_weight ?? 0} ({ev?.confidence ?? "low"}).</p>
                              <ul className="divide-y divide-line rounded-xl bg-card-tint px-3">
                                {(ev?.items ?? []).map((it, k) => (
                                  <li key={k} className="flex justify-between gap-3 py-2"><span>Item {it.question_id.toUpperCase()} — {it.reason}</span><span className="tabular-nums text-muted">{Math.round(it.credit * 100)}% × {it.weight}</span></li>
                                ))}
                                {!ev?.items?.length && <li className="py-2 text-muted">No direct evidence.</li>}
                              </ul>
                            </div>
                          </motion.div>
                        )}
                      </AnimatePresence>
                    </div>
                  );
                })}
              </CardBody>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
