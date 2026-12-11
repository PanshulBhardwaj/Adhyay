"use client";

import Link from "next/link";
import * as React from "react";
import { AuthCard } from "@/components/app/auth-card";
import { Button } from "@/components/ui/button";
import { FieldError, Input, Label } from "@/components/ui/form";
import { Alert } from "@/components/ui/misc";
import { supabase } from "@/lib/supabase/client";

/** Email + password only. No date of birth or age question here — age assurance happens at the consent
 *  step after signup, before any personal data beyond the account itself is processed. */
export default function SignupPage() {
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [done, setDone] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const weak = password.length > 0 && password.length < 10;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (weak) return;
    setBusy(true); setError(null);
    const { error } = await supabase().auth.signUp({ email, password, options: { emailRedirectTo: `${process.env.NEXT_PUBLIC_SITE_URL ?? window.location.origin}/auth/callback?next=/consent` } });
    setBusy(false);
    if (error && error.status === 429) return setError("Too many attempts. Please wait a few minutes.");
    if (error && error.code === "weak_password") return setError("Please choose a stronger password.");
    // Same response whether or not the email is already registered (avoids account enumeration).
    setDone(true);
  }

  if (done) {
    return <AuthCard title="Check your email" subtitle={`If ${email} can be registered, we've sent a confirmation link. Open it on this device to continue.`} footer={<Link href="/login" className="underline">Back to log in</Link>}>{null}</AuthCard>;
  }
  return (
    <AuthCard title="Create your account" subtitle="Just an email and password to start." footer={<>Already have an account? <Link href="/login" className="font-medium text-ink underline underline-offset-2">Log in</Link></>}>
      <form onSubmit={submit} className="space-y-4">
        <div><Label htmlFor="email">Email</Label><Input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div>
          <Label htmlFor="password">Password</Label>
          <Input id="password" type="password" autoComplete="new-password" required minLength={10} value={password} onChange={(e) => setPassword(e.target.value)} aria-invalid={weak} aria-describedby="pw-help" />
          {weak ? <FieldError id="pw-help">Use at least 10 characters.</FieldError> : <p id="pw-help" className="mt-1.5 text-sm text-muted">At least 10 characters.</p>}
        </div>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>Create account</Button>
        <p className="text-center text-xs text-muted">By continuing you agree to our <Link href="/terms" className="underline">Terms</Link> and <Link href="/privacy" className="underline">Privacy Policy</Link>.</p>
      </form>
    </AuthCard>
  );
}
