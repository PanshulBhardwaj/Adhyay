"use client";

import { useSearchParams } from "next/navigation";
import * as React from "react";
import { AuthCard } from "@/components/app/auth-card";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/form";
import { Alert, Skeleton } from "@/components/ui/misc";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
interface Info { student: string; data_processed: string[]; not_done: string[]; rights: string }

/** Public page for a parent/guardian. The token in the link is single-use and expires. */
function GuardianInner() {
  const token = useSearchParams().get("token") ?? "";
  const [info, setInfo] = React.useState<Info | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [confirm, setConfirm] = React.useState(false);
  const [done, setDone] = React.useState<null | "grant" | "deny">(null);
  const [busy, setBusy] = React.useState(false);

  React.useEffect(() => {
    if (!token) return;
    let alive = true;
    fetch(`${BASE}/guardian/consent/${encodeURIComponent(token)}`)
      .then(async (r) => { if (!alive) return; if (r.ok) setInfo(await r.json()); else setError("This link is invalid or has expired."); })
      .catch(() => { if (alive) setError("Could not reach the server."); });
    return () => { alive = false; };
  }, [token]);

  async function decide(decision: "grant" | "deny") {
    setBusy(true);
    const r = await fetch(`${BASE}/guardian/consent/${encodeURIComponent(token)}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ decision, guardian_confirms_relationship: confirm }) });
    setBusy(false);
    if (r.ok) setDone(decision); else setError("This link is invalid, expired or already used.");
  }

  return (
    <AuthCard title="Parent / guardian consent" subtitle="A student has asked to use Adhyay, a JEE study tool, and named you as their parent or guardian.">
      {!token || error ? <Alert tone="danger">{error ?? "This link is incomplete."}</Alert> : done ? (
        <Alert tone="ok">{done === "grant" ? "Thank you — consent recorded. The student can now continue." : "Recorded. No personal data will be processed for this student."}</Alert>
      ) : !info ? <Skeleton className="h-48" /> : (
        <div className="space-y-5 text-[15px]">
          <p>Student account: <b>{info.student}</b></p>
          <div><p className="mb-1 font-medium">What Adhyay processes</p><ul className="list-disc space-y-1 pl-5 text-muted">{info.data_processed.map((x) => <li key={x}>{x}</li>)}</ul></div>
          <div><p className="mb-1 font-medium">What Adhyay does not do</p><ul className="list-disc space-y-1 pl-5 text-muted">{info.not_done.map((x) => <li key={x}>{x}</li>)}</ul></div>
          <p className="text-sm text-muted">{info.rights}</p>
          <Checkbox id="rel" checked={confirm} onChange={setConfirm}>I confirm I am this student's parent or legal guardian.</Checkbox>
          <div className="flex gap-3">
            <Button variant="accent" disabled={!confirm} loading={busy} onClick={() => decide("grant")}>I consent</Button>
            <Button variant="soft" disabled={!confirm || busy} onClick={() => decide("deny")}>I do not consent</Button>
          </div>
        </div>
      )}
    </AuthCard>
  );
}

export default function GuardianConsentPage() {
  return <React.Suspense><GuardianInner /></React.Suspense>;
}
