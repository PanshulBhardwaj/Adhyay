"use client";

import { FileText, History } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import * as React from "react";
import { Card, CardBody } from "@/components/ui/card";
import { Segmented } from "@/components/ui/form";
import { Badge, EmptyState, PageHeader, Skeleton } from "@/components/ui/misc";
import { EXAM_LABEL, SUBJECT_LABEL, type DocumentItem } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/utils";

type F = "all" | "physics" | "chemistry" | "mathematics";

function HistoryInner() {
  const params = useSearchParams();
  const [filter, setFilter] = React.useState<F>((params.get("subject") as F) ?? "all");
  const { data, loading } = useApi<DocumentItem[]>("/documents");
  const rows = (data ?? []).filter((d) => filter === "all" || d.subject === filter);
  return (
    <div>
      <PageHeader title="Generation history" subtitle="Every personalised document, with the profile version it used." />
      <Segmented name="f" label="Subject" className="mb-5" value={filter} onChange={setFilter}
        options={[{ value: "all", label: "All" }, { value: "physics", label: "Physics" }, { value: "chemistry", label: "Chemistry" }, { value: "mathematics", label: "Mathematics" }]} />
      <Card>
        <CardBody className="py-2">
          {loading ? <Skeleton className="my-4 h-40" /> : rows.length === 0 ? <EmptyState icon={<History className="h-5 w-5" />} title="No documents" body="Generated study documents will appear here." /> : (
            <ul className="divide-y divide-line">
              {rows.map((d) => (
                <li key={d.id}>
                  <Link href={`/documents/${d.id}`} className="flex items-center gap-4 py-4 hover:opacity-80">
                    <span className="grid h-11 w-11 flex-none place-items-center rounded-full bg-blue-soft"><FileText className="h-5 w-5 text-blue" aria-hidden /></span>
                    <span className="min-w-0 flex-1"><span className="block truncate font-medium">{d.title}</span>
                      <span className="block text-sm text-muted">{SUBJECT_LABEL[d.subject]} · {EXAM_LABEL[d.exam_target]} · profile v{d.profile_version} · {formatDate(d.created_at)}</span></span>
                    <Badge tone={d.generation_status === "ready" ? "ok" : d.generation_status === "failed" ? "danger" : "blue"}>{d.generation_status === "ready" ? "Ready" : d.generation_status === "failed" ? "Failed" : "Generating"}</Badge>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardBody>
      </Card>
    </div>
  );
}

export default function HistoryPage() {
  return <React.Suspense><HistoryInner /></React.Suspense>;
}
