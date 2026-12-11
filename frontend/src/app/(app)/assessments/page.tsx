"use client";

import { ClipboardCheck } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { MathText } from "@/components/app/math-text";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Badge, EmptyState, PageHeader, Skeleton } from "@/components/ui/misc";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/utils";

interface Attempt { id: string; status: string; started_at: string; completed_at: string | null; answered: number; total: number }
interface Review { id: string; prompt: string; correctness: number | null; error_category: string | null; correct_answer: string[] | number; explanation: string; options: { id: string; text: string }[] }

export default function AssessmentsPage() {
  const { data, loading } = useApi<Attempt[]>("/assessments");
  const [review, setReview] = React.useState<{ id: string; items: Review[] } | null>(null);

  return (
    <div>
      <PageHeader title="Assessments" subtitle="Each completed assessment creates a new version of your learning profile."
        action={<Button asChild variant="accent"><Link href="/assessment">{data?.some((a) => a.status === "in_progress") ? "Continue assessment" : "Take assessment"}</Link></Button>} />
      <Card>
        <CardBody className="py-2">
          {loading ? <Skeleton className="my-4 h-32" /> : !data?.length ? <EmptyState icon={<ClipboardCheck className="h-5 w-5" />} title="No assessments yet" body="Take the diagnostic to build your profile." /> : (
            <ul className="divide-y divide-line">
              {data.map((a) => (
                <li key={a.id} className="flex flex-wrap items-center gap-4 py-4">
                  <span className="flex-1"><span className="block font-medium">Diagnostic assessment</span><span className="block text-sm text-muted">{formatDate(a.completed_at ?? a.started_at)} · {a.answered}/{a.total} answered</span></span>
                  <Badge tone={a.status === "completed" ? "ok" : "blue"}>{a.status === "completed" ? "Completed" : "In progress"}</Badge>
                  {a.status === "completed" && <Button size="sm" variant="soft" onClick={async () => setReview({ id: a.id, items: await api<Review[]>(`/assessments/${a.id}/review`) })}>Review answers</Button>}
                </li>
              ))}
            </ul>
          )}
        </CardBody>
      </Card>
      {review && (
        <Card className="mt-5">
          <CardHeader title="Answer review" action={<Button size="sm" variant="ghost" onClick={() => setReview(null)}>Close</Button>} />
          <CardBody className="space-y-4">
            {review.items.map((r, k) => (
              <div key={r.id} className="rounded-2xl border border-line bg-white p-4">
                <div className="mb-2 flex items-center gap-2 text-sm"><span className="font-medium">Q{k + 1}</span>
                  {r.correctness === null ? <Badge>Not answered</Badge> : r.correctness >= 1 ? <Badge tone="ok">Correct</Badge> : r.correctness > 0 ? <Badge tone="lime">Partly correct</Badge> : <Badge tone="danger">{r.error_category ? `Incorrect · ${r.error_category}` : "Incorrect"}</Badge>}</div>
                <MathText className="text-sm">{r.prompt}</MathText>
                <p className="mt-2 text-sm"><b>Answer:</b> {Array.isArray(r.correct_answer) ? r.correct_answer.map((c) => c.toUpperCase()).join(", ") : r.correct_answer}</p>
                <p className="mt-1 text-sm text-muted">{r.explanation}</p>
              </div>
            ))}
          </CardBody>
        </Card>
      )}
    </div>
  );
}
