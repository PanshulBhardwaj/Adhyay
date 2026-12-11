"use client";

import { ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as React from "react";
import { useSession } from "@/components/app/session";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Checkbox, Input, Label, Segmented } from "@/components/ui/form";
import { Alert, PageHeader } from "@/components/ui/misc";
import { api } from "@/lib/api";

/** Age-assurance & consent gate. Runs after signup, before any assessment answers or uploads are processed.
 *  Asks for an age band only (no date of birth). Students under 18 need a parent/guardian's consent. */
export default function ConsentPage() {
  const { me, refresh } = useSession();
  const router = useRouter();
  const [band, setBand] = React.useState<"adult" | "under_18" | null>(null);
  const [terms, setTerms] = React.useState(false);
  const [privacy, setPrivacy] = React.useState(false);
  const [ai, setAi] = React.useState(false);
  const [guardian, setGuardian] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [sent, setSent] = React.useState(false);

  if (me?.processing_allowed) {
    return <Card className="mx-auto max-w-xl p-8"><p className="mb-4">Consent is in place. You can withdraw it any time in Settings.</p><Button asChild><Link href="/dashboard">Go to dashboard</Link></Button></Card>;
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      const r = await api<{ processing_allowed: boolean; guardian_consent_pending: boolean }>("/consent", {
        method: "POST", json: { age_band: band, accept_terms: terms, accept_privacy_policy: privacy, accept_ai_processing: ai, guardian_email: band === "under_18" ? guardian : null },
      });
      await refresh();
      if (r.processing_allowed) router.replace("/onboarding");
      else setSent(true);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save consent."); }
    finally { setBusy(false); }
  }

  const pending = sent || me?.guardian_consent_pending;
  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader title="Before we begin" subtitle="We only process your answers and study files after this step. It takes a minute." />
      {pending && <div className="mb-5"><Alert tone="ok">We've emailed your parent or guardian. Once they approve, refresh this page to continue. You can send a new request below if needed.</Alert></div>}
      <Card>
        <CardHeader title="Age & consent" action={<ShieldCheck className="h-5 w-5 text-muted" aria-hidden />} />
        <CardBody>
          <form onSubmit={submit} className="space-y-6">
            <Segmented name="age" label="Which applies to you?" value={band} onChange={setBand}
              options={[{ value: "under_18", label: "I am under 18" }, { value: "adult", label: "I am 18 or older" }]} />
            {band === "under_18" && (
              <div>
                <Label htmlFor="guardian">Parent or guardian's email</Label>
                <Input id="guardian" type="email" required value={guardian} onChange={(e) => setGuardian(e.target.value)} autoComplete="off" />
                <p className="mt-1.5 text-sm text-muted">They'll receive a link explaining what Adhyay processes and can approve or decline. Nothing is processed until they approve.</p>
              </div>
            )}
            <div className="space-y-3 rounded-2xl bg-card-tint p-4">
              <Checkbox id="t" checked={terms} onChange={setTerms}>I agree to the <Link href="/terms" target="_blank" className="underline">Terms of Service</Link>.</Checkbox>
              <Checkbox id="p" checked={privacy} onChange={setPrivacy}>I have read the <Link href="/privacy" target="_blank" className="underline">Privacy Policy</Link>.</Checkbox>
              <Checkbox id="a" checked={ai} onChange={setAi}>I agree that my assessment answers and uploaded PDFs are processed by AI services to create my study material. They are not used to train AI models and are never shown to other students.</Checkbox>
            </div>
            {error && <Alert tone="danger">{error}</Alert>}
            <Button type="submit" variant="accent" size="lg" loading={busy} disabled={!band || !terms || !privacy || !ai || (band === "under_18" && !guardian)}>
              {band === "under_18" ? "Send request to my guardian" : "Continue"}
            </Button>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
