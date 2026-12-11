"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { AuthCard } from "@/components/app/auth-card";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/form";
import { Alert } from "@/components/ui/misc";
import { supabase } from "@/lib/supabase/client";

function safeNext(n: string | null): string {
  // Only allow same-site relative paths (prevents open redirects like //evil.com or https://evil.com).
  return n && n.startsWith("/") && !n.startsWith("//") && !n.includes("\\") ? n : "/dashboard";
}

function LoginInner() {
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    const { error } = await supabase().auth.signInWithPassword({ email, password });
    setBusy(false);
    // Generic message: never reveal whether the email exists.
    if (error) return setError(error.status === 429 ? "Too many attempts. Please wait a few minutes." : "Email or password is incorrect.");
    router.replace(safeNext(params.get("next")));
    router.refresh();
  }

  return (
    <AuthCard title="Welcome back" subtitle="Log in to continue your preparation." footer={<>New here? <Link href="/signup" className="font-medium text-ink underline underline-offset-2">Create an account</Link></>}>
      {params.get("deleted") && <div className="mb-4"><Alert tone="ok">Your account has been deleted.</Alert></div>}
      <form onSubmit={submit} className="space-y-4">
        <div><Label htmlFor="email">Email</Label><Input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div>
          <div className="flex items-center justify-between"><Label htmlFor="password">Password</Label><Link href="/forgot-password" className="mb-1.5 text-sm text-muted hover:text-ink">Forgot?</Link></div>
          <Input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>Log in</Button>
      </form>
    </AuthCard>
  );
}

export default function LoginPage() {
  return <React.Suspense><LoginInner /></React.Suspense>;
}
