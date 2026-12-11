"use client";

import { BookOpen, Download, FilePlus2, Sparkles, Trash2 } from "lucide-react";
import Link from "next/link";
import * as React from "react";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { Badge, EmptyState, PageHeader, Skeleton } from "@/components/ui/misc";
import { useToast } from "@/components/ui/toast";
import { api, downloadFile } from "@/lib/api";
import { EXAM_LABEL, SUBJECT_LABEL, type Material } from "@/lib/types";
import { formatBytes, formatDate } from "@/lib/utils";

export default function MaterialsPage() {
  const toast = useToast();
  const [items, setItems] = React.useState<Material[] | null>(null);
  React.useEffect(() => { api<Material[]>("/materials").then(setItems).catch((e) => toast("error", e.message)); }, [toast]);

  async function remove(m: Material) {
    if (!confirm(`Delete "${m.filename}" and every study document generated from it? This can't be undone.`)) return;
    try { await api(`/materials/${m.id}`, { method: "DELETE" }); setItems((x) => x?.filter((y) => y.id !== m.id) ?? null); toast("ok", "Material deleted."); }
    catch (e) { toast("error", e instanceof Error ? e.message : "Delete failed."); }
  }

  return (
    <div>
      <PageHeader title="Study materials" subtitle="Your uploaded PDFs. Originals stay available separately from anything generated from them."
        action={<Button asChild variant="accent"><Link href="/generate"><FilePlus2 className="h-4 w-4" /> Upload PDF</Link></Button>} />
      <Card>
        <CardBody className="py-2">
          {!items ? <Skeleton className="my-4 h-40" /> : items.length === 0 ? (
            <EmptyState icon={<BookOpen className="h-5 w-5" />} title="No materials yet" body="Upload a chapter PDF to generate your first personalised study document." />
          ) : (
            <ul className="divide-y divide-line">
              {items.map((m) => (
                <li key={m.id} className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center">
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{m.chapter}</p>
                    <p className="truncate text-sm text-muted">{m.filename} · {m.page_count} pages · {formatBytes(m.size_bytes)} · {formatDate(m.created_at)}</p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge>{SUBJECT_LABEL[m.subject]}</Badge><Badge tone="outline">{EXAM_LABEL[m.exam_target]}</Badge>
                    <Button asChild size="sm" variant="primary"><Link href={`/generate?material=${m.id}`}><Sparkles className="h-4 w-4" /> Generate</Link></Button>
                    <Button size="sm" variant="soft" onClick={() => downloadFile(`/materials/${m.id}/download`, m.filename).catch((e) => toast("error", e.message))} aria-label={`Download ${m.filename}`}><Download className="h-4 w-4" /></Button>
                    <Button size="sm" variant="ghost" onClick={() => remove(m)} aria-label={`Delete ${m.filename}`}><Trash2 className="h-4 w-4" /></Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
