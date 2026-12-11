"use client";

import { Download, ShieldOff, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useSession } from "@/components/app/session";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/form";
import { Alert, PageHeader } from "@/components/ui/misc";
import { useToast } from "@/components/ui/toast";
import { api } from "@/lib/api";
import { supabase } from "@/lib/supabase/client";

export default function SettingsPage() {
  const { me, refresh } = useSession();
  const router = useRouter();
  const toast = useToast();
  const [confirmText, setConfirmText] = React.useState("");
  const [busy, setBusy] = React.useState<string | null>(null);

  async function exportData() {
    setBusy("export");
    try {
      const data = await api<unknown>("/me/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
      const a = document.createElement("a"); a.href = url; a.download = "adhyay-my-data.json"; a.click(); URL.revokeObjectURL(url);
    } catch (e) { toast("error", e instanceof Error ? e.message : "Export failed."); }
    finally { setBusy(null); }
  }
  async function withdraw() {
    if (!confirm("Withdraw consent? Assessments, uploads and generation will stop until you consent again. Your existing data is kept until you delete it.")) return;
    setBusy("withdraw");
    try { await api("/consent/withdraw", { method: "POST" }); await refresh(); toast("ok", "Consent withdrawn."); }
    finally { setBusy(null); }
  }
  async function deleteAccount() {
    setBusy("delete");
    try {
      await api("/me", { method: "DELETE", json: { confirm: confirmText } });
      await supabase().auth.signOut();
      router.replace("/?deleted=1");
    } catch (e) { toast("error", e instanceof Error ? e.message : "Deletion failed."); setBusy(null); }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeader title="Settings & privacy" subtitle={me?.email} />
      <Card>
        <CardHeader title="Preparation details" />
        <CardBody><p className="mb-4 text-sm text-muted">Exam target, class and preparation stage.</p><Button asChild variant="soft"><Link href="/onboarding">Edit</Link></Button></CardBody>
      </Card>
      <Card delay={0.04}>
        <CardHeader title="Your data" />
        <CardBody className="space-y-4">
          <p className="text-sm text-muted">Download everything we hold about you: account, assessments, profiles, uploads list and consent history.</p>
          <Button variant="soft" onClick={exportData} loading={busy === "export"}><Download className="h-4 w-4" /> Export my data (JSON)</Button>
          <p className="text-sm text-muted">Individual uploads and generated documents can be deleted from <Link className="underline" href="/materials">Study materials</Link> and <Link className="underline" href="/history">History</Link>.</p>
        </CardBody>
      </Card>
      <Card delay={0.08}>
        <CardHeader title="Consent" />
        <CardBody className="space-y-4">
          <p className="text-sm">Status: <b>{me?.processing_allowed ? "Active" : me?.guardian_consent_pending ? "Waiting for guardian" : "Not given"}</b></p>
          {me?.processing_allowed ? <Button variant="outline" onClick={withdraw} loading={busy === "withdraw"}><ShieldOff className="h-4 w-4" /> Withdraw consent</Button>
            : <Button asChild variant="accent"><Link href="/consent">Give consent</Link></Button>}
        </CardBody>
      </Card>
      <Card delay={0.12}>
        <CardHeader title="Delete account" />
        <CardBody className="space-y-4">
          <Alert tone="danger">This permanently deletes your account, assessments, learning profiles, uploaded PDFs and generated documents.</Alert>
          <div><Label htmlFor="confirm">Type <b>DELETE MY ACCOUNT</b> to confirm</Label><Input id="confirm" value={confirmText} onChange={(e) => setConfirmText(e.target.value)} autoComplete="off" /></div>
          <Button variant="danger" disabled={confirmText !== "DELETE MY ACCOUNT"} loading={busy === "delete"} onClick={deleteAccount}><Trash2 className="h-4 w-4" /> Delete everything</Button>
        </CardBody>
      </Card>
    </div>
  );
}
