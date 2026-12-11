"use client";

import { AnimatePresence, motion } from "framer-motion";
import { FileText, Lock, UploadCloud, X } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { useSession } from "@/components/app/session";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Input, Label, Segmented } from "@/components/ui/form";
import { Alert, PageHeader, ProgressBar } from "@/components/ui/misc";
import { api, uploadWithProgress } from "@/lib/api";
import type { Job, Material } from "@/lib/types";
import { cn, formatBytes } from "@/lib/utils";

const MAX_BYTES = 25 * 1024 * 1024;
type Subject = "physics" | "chemistry" | "mathematics";
type Exam = "main" | "advanced" | "both";
const PILOT: Record<Subject, string> = { physics: "Rotational Motion", chemistry: "General Organic Chemistry", mathematics: "Integration" };

async function looksLikePdf(f: File): Promise<boolean> {
  const head = new Uint8Array(await f.slice(0, 5).arrayBuffer());
  return String.fromCharCode(...head) === "%PDF-";
}

function GenerateInner() {
  const { me } = useSession();
  const router = useRouter();
  const params = useSearchParams();
  const [subject, setSubject] = React.useState<Subject | null>(null);
  const [chapter, setChapter] = React.useState("");
  const [examChoice, setExam] = React.useState<Exam | null>(null);
  const exam: Exam | null = examChoice ?? ((me?.student_profile?.exam_target as Exam | undefined) ?? null);
  const [file, setFile] = React.useState<File | null>(null);
  const [drag, setDrag] = React.useState(false);
  const [progress, setProgress] = React.useState<number | null>(null);
  const [phase, setPhase] = React.useState<"idle" | "uploading" | "validating" | "starting">("idle");
  const [error, setError] = React.useState<string | null>(null);
  const inputRef = React.useRef<HTMLInputElement>(null);
  const existing = params.get("material");


  async function pick(f: File | undefined) {
    setError(null);
    if (!f) return;
    if (f.size > MAX_BYTES) return setError(`This file is ${formatBytes(f.size)} — the limit is 25 MB.`);
    if (!(await looksLikePdf(f))) return setError("This doesn't look like a PDF. Only PDF files are supported.");
    setFile(f);
  }

  async function startGeneration(materialId: string) {
    setPhase("starting");
    const job = await api<Job>(`/materials/${materialId}/generate`, { method: "POST" });
    router.push(`/documents/${job.document_id}`);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file || !subject || !exam) return;
    setError(null); setPhase("uploading"); setProgress(0);
    try {
      const form = new FormData();
      form.set("subject", subject); form.set("chapter", chapter.trim()); form.set("exam_target", exam); form.set("file", file);
      const m = await uploadWithProgress<Material>("/materials", form, (f) => { setProgress(f * 100); if (f >= 1) setPhase("validating"); });
      await startGeneration(m.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
      setPhase("idle"); setProgress(null);
    }
  }

  if (me && !me.has_learning_profile) {
    return <Card className="mx-auto max-w-xl p-8"><p className="mb-4">Your study PDF is tailored to your learning profile, so please complete the assessment first.</p><Button asChild variant="accent"><Link href="/assessment">Start assessment</Link></Button></Card>;
  }

  if (existing) {
    return (
      <Card className="mx-auto max-w-xl p-8">
        <p className="mb-4">Generate a new personalised document from this material using your latest learning profile?</p>
        {error && <div className="mb-4"><Alert tone="danger">{error}</Alert></div>}
        <Button variant="accent" loading={phase === "starting"} onClick={() => startGeneration(existing).catch((e) => { setError(e.message); setPhase("idle"); })}>Generate</Button>
      </Card>
    );
  }

  const busy = phase !== "idle";
  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title="Generate a study PDF" subtitle="Upload a chapter from your coaching module, textbook or notes. We keep its structure and add teaching that fits how you learn." />
      <Card>
        <CardBody>
          <form onSubmit={submit} className="space-y-6">
            <Segmented name="subject" label="Subject" value={subject} onChange={(v) => { setSubject(v); if (!chapter) setChapter(PILOT[v]); }}
              options={[{ value: "physics", label: "Physics" }, { value: "chemistry", label: "Chemistry" }, { value: "mathematics", label: "Mathematics" }]} />
            <div>
              <Label htmlFor="chapter">Chapter</Label>
              <Input id="chapter" required minLength={2} maxLength={120} value={chapter} onChange={(e) => setChapter(e.target.value)} placeholder="e.g. Rotational Motion" list="pilot-chapters" />
              <datalist id="pilot-chapters">{Object.values(PILOT).map((c) => <option key={c} value={c} />)}</datalist>
            </div>
            <Segmented name="exam" label="Exam target" value={exam} onChange={setExam}
              options={[{ value: "main", label: "JEE Main" }, { value: "advanced", label: "JEE Advanced" }, { value: "both", label: "Both" }]} />

            <div>
              <span className="mb-1.5 block text-sm font-medium">PDF file</span>
              <AnimatePresence mode="wait">
                {!file ? (
                  <motion.button key="drop" type="button" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
                    onClick={() => inputRef.current?.click()}
                    onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
                    onDrop={(e) => { e.preventDefault(); setDrag(false); void pick(e.dataTransfer.files[0]); }}
                    className={cn("flex w-full flex-col items-center gap-3 rounded-[24px] border-2 border-dashed px-6 py-12 text-center transition-colors",
                      drag ? "border-blue bg-blue-soft/50" : "border-black/10 bg-card-tint/60 hover:border-black/25")}>
                    <motion.span animate={drag ? { y: -4 } : { y: 0 }} className="grid h-12 w-12 place-items-center rounded-2xl bg-white shadow-sm"><UploadCloud className="h-6 w-6 text-blue" aria-hidden /></motion.span>
                    <span className="font-medium">Drop your PDF here or click to choose</span>
                    <span className="text-sm text-muted">One chapter, up to 25 MB and 120 pages. Text PDFs work best.</span>
                  </motion.button>
                ) : (
                  <motion.div key="file" initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} className="flex items-center gap-4 rounded-[24px] border border-line bg-white p-4">
                    <span className="grid h-12 w-12 place-items-center rounded-2xl bg-blue-soft"><FileText className="h-6 w-6 text-blue" aria-hidden /></span>
                    <div className="min-w-0 flex-1"><p className="truncate font-medium">{file.name}</p><p className="text-sm text-muted">{formatBytes(file.size)} · PDF</p>
                      {progress !== null && <div className="mt-2"><ProgressBar value={progress} label="Upload progress" /></div>}</div>
                    {!busy && <button type="button" aria-label="Remove file" onClick={() => setFile(null)} className="rounded-full p-2 text-muted hover:bg-black/5"><X className="h-4 w-4" /></button>}
                  </motion.div>
                )}
              </AnimatePresence>
              <input ref={inputRef} type="file" accept="application/pdf,.pdf" className="sr-only" aria-label="Choose PDF" onChange={(e) => void pick(e.target.files?.[0])} />
            </div>

            <div className="flex gap-3 rounded-2xl bg-card-tint p-4 text-sm text-muted">
              <Lock className="mt-0.5 h-4 w-4 flex-none" aria-hidden />
              <p>Your file is stored privately and only you can access it. It's checked for unsafe content, processed by AI only to build your document, never used to train AI models and never shared with other students. You can delete it and anything generated from it at any time. Please only upload material you're allowed to use for your own study.</p>
            </div>
            <div aria-live="polite">{error && <Alert tone="danger">{error}</Alert>}
              {phase === "validating" && <Alert>Uploaded. Checking the file is a safe, readable PDF…</Alert>}</div>
            <Button type="submit" size="lg" variant="accent" loading={busy} disabled={!file || !subject || !exam || chapter.trim().length < 2}>
              {phase === "uploading" ? `Uploading ${Math.round(progress ?? 0)}%` : phase === "validating" ? "Checking file…" : phase === "starting" ? "Starting…" : "Upload & generate"}
            </Button>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}

export default function GeneratePage() {
  return <React.Suspense><GenerateInner /></React.Suspense>;
}
