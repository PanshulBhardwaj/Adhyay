"use client";

import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, Check, Download, FileText, Loader2, RotateCcw, Trash2 } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import * as React from "react";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Alert, Badge, PageHeader, Skeleton } from "@/components/ui/misc";
import { useToast } from "@/components/ui/toast";
import { api, downloadFile } from "@/lib/api";
import { DIM_SHORT, EXAM_LABEL, SUBJECT_LABEL, type DocumentItem, type Job } from "@/lib/types";
import { cn, formatDate } from "@/lib/utils";

const STAGE_LABEL: Record<string, string> = {
  upload_received: "Upload received", extracting: "Extracting content", structuring: "Understanding chapter structure",
  applying_profile: "Applying your learning profile", generating_explanations: "Generating personalised explanations",
  creating_questions: "Creating practice questions", validating: "Validating mathematical content", rendering: "Rendering final PDF", ready: "Ready to download",
};

/** Shows the worker's real current stage (polled from the job record) — no synthetic percentages. */
function StageTracker({ job }: { job: Job }) {
  const currentIdx = job.stages.indexOf(job.stage);
  return (
    <ol className="space-y-1" aria-label="Generation progress">
      {job.stages.map((s, idx) => {
        const done = job.completed_stages.includes(s) || (job.status === "succeeded" && idx <= currentIdx);
        const active = !done && idx === currentIdx && job.status !== "failed";
        const failed = job.status === "failed" && idx === currentIdx;
        return (
          <motion.li key={s} layout className={cn("flex items-center gap-3 rounded-2xl px-3 py-2.5 transition-colors", active && "bg-blue-soft/60")} aria-current={active ? "step" : undefined}>
            <span className={cn("grid h-7 w-7 flex-none place-items-center rounded-full border text-xs",
              done ? "border-ink bg-ink text-white" : failed ? "border-danger bg-danger-soft text-danger" : active ? "border-blue text-blue" : "border-black/10 text-faint")}>
              <AnimatePresence mode="wait" initial={false}>
                {done ? <motion.span key="d" initial={{ scale: 0 }} animate={{ scale: 1 }}><Check className="h-4 w-4" aria-hidden /></motion.span>
                  : failed ? <AlertTriangle key="f" className="h-3.5 w-3.5" aria-hidden />
                  : active ? <Loader2 key="a" className="h-4 w-4 animate-spin" aria-hidden /> : <span key="n">{idx + 1}</span>}
              </AnimatePresence>
            </span>
            <span className={cn("text-[15px]", done ? "text-ink" : active ? "font-medium text-ink" : failed ? "text-danger" : "text-muted")}>{STAGE_LABEL[s] ?? s}</span>
            <span className="sr-only">{done ? "done" : active ? "in progress" : failed ? "failed" : "waiting"}</span>
          </motion.li>
        );
      })}
    </ol>
  );
}

export default function DocumentPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const toast = useToast();
  const [doc, setDoc] = React.useState<DocumentItem | null>(null);
  const [job, setJob] = React.useState<Job | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState<string | null>(null);

  const load = React.useCallback(async () => {
    try {
      const d = await api<DocumentItem>(`/documents/${id}`);
      setDoc(d);
      if (d.job_id) setJob(await api<Job>(`/jobs/${d.job_id}`));
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load this document."); }
  }, [id]);

  React.useEffect(() => {
    let alive = true;
    api<DocumentItem>(`/documents/${id}`)
      .then(async (d) => { if (!alive) return; setDoc(d); if (d.job_id) { const j = await api<Job>(`/jobs/${d.job_id}`); if (alive) setJob(j); } })
      .catch((e) => { if (alive) setError(e instanceof Error ? e.message : "Could not load this document."); });
    return () => { alive = false; };
  }, [id]);
  React.useEffect(() => {
    if (!job || job.status === "succeeded" || job.status === "failed") return;
    const t = setInterval(async () => {
      try {
        const j = await api<Job>(`/jobs/${job.id}`);
        setJob(j);
        if (j.status === "succeeded") { toast("ok", "Your study document is ready."); void load(); }
      } catch { /* keep polling */ }
    }, 2500);
    return () => clearInterval(t);
  }, [job, load, toast]);

  async function retry() {
    if (!job) return;
    setBusy("retry");
    try { setJob(await api<Job>(`/jobs/${job.id}/retry`, { method: "POST" })); }
    catch (e) { toast("error", e instanceof Error ? e.message : "Retry failed."); }
    finally { setBusy(null); }
  }
  async function remove() {
    if (!confirm("Delete this generated document? The original upload is kept.")) return;
    setBusy("delete");
    try { await api(`/documents/${id}`, { method: "DELETE" }); toast("ok", "Document deleted."); router.push("/history"); }
    catch (e) { toast("error", e instanceof Error ? e.message : "Could not delete."); setBusy(null); }
  }

  if (error) return <Alert tone="danger">{error}</Alert>;
  if (!doc) return <Skeleton className="h-96" />;
  const ready = doc.generation_status === "ready";
  const fname = `${doc.chapter} - personalised.pdf`.replace(/[^\w .-]/g, "_");

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader title={doc.title} subtitle={`${SUBJECT_LABEL[doc.subject] ?? doc.subject} · ${EXAM_LABEL[doc.exam_target] ?? doc.exam_target}`} />
      <div className="grid gap-5 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <Card>
          <CardHeader title={ready ? "Ready" : job?.status === "failed" ? "Generation stopped" : "Generating your document"} />
          <CardBody>
            {job ? <StageTracker job={job} /> : <Skeleton className="h-64" />}
            {job?.status === "failed" && job.error && (
              <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="mt-4 space-y-3">
                <Alert tone="danger">{job.error.message}</Alert>
                <Button variant="primary" onClick={retry} loading={busy === "retry"}><RotateCcw className="h-4 w-4" /> Retry</Button>
              </motion.div>
            )}
            {job && job.status !== "failed" && !ready && <p className="mt-4 text-sm text-muted" aria-live="polite">This usually takes a few minutes. You can leave this page — it will keep going and appear in History.</p>}
          </CardBody>
        </Card>
        <Card delay={0.05}>
          <CardHeader title="Document" />
          <CardBody className="space-y-5">
            <dl className="grid grid-cols-2 gap-3 text-sm">
              <div><dt className="text-muted">Generated</dt><dd className="font-medium">{formatDate(doc.created_at)}</dd></div>
              <div><dt className="text-muted">Learning profile</dt><dd className="font-medium">Version {doc.profile_version ?? "—"}</dd></div>
              <div><dt className="text-muted">Validation</dt><dd>{doc.validation_status === "passed" ? <Badge tone="ok">Passed</Badge> : doc.validation_status === "passed_with_warnings" ? <Badge tone="lime">Passed with notes</Badge> : <Badge>Pending</Badge>}</dd></div>
              <div><dt className="text-muted">Verified questions</dt><dd className="font-medium">{doc.validation_summary.questions ?? "—"}</dd></div>
            </dl>
            {doc.teaching_plan?.primary && <p className="rounded-2xl bg-card-tint p-3 text-sm">Taught with emphasis on <b>{DIM_SHORT[doc.teaching_plan.primary]}</b>{doc.teaching_plan.secondary && <> and <b>{DIM_SHORT[doc.teaching_plan.secondary]}</b></>}.</p>}
            {doc.validation_summary.warnings.length > 0 && <p className="text-xs text-muted">Topics with lighter coverage: {doc.validation_summary.warnings.join(", ")}.</p>}
            <div className="flex flex-wrap gap-2">
              <Button variant="accent" disabled={!ready} loading={busy === "dl"} onClick={async () => { setBusy("dl"); try { await downloadFile(`/documents/${id}/download`, fname); } catch (e) { toast("error", e instanceof Error ? e.message : "Download failed"); } setBusy(null); }}>
                <Download className="h-4 w-4" /> Download PDF
              </Button>
              <Button variant="soft" disabled={!doc.original_available} onClick={() => downloadFile(`/materials/${doc.material_id}/download`, "original.pdf").catch((e) => toast("error", e.message))}>
                <FileText className="h-4 w-4" /> Original PDF
              </Button>
              {ready && <Button asChild variant="outline"><Link href={`/practice?document=${id}`}>Practise questions</Link></Button>}
              <Button variant="ghost" onClick={remove} loading={busy === "delete"} aria-label="Delete document"><Trash2 className="h-4 w-4" /></Button>
            </div>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
