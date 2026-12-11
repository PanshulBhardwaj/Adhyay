"use client";

import { usePathname, useRouter } from "next/navigation";
import * as React from "react";
import { api, ApiError } from "@/lib/api";
import type { Me } from "@/lib/types";

const Ctx = React.createContext<{ me: Me | null; refresh: () => Promise<void> }>({ me: null, refresh: async () => {} });

const OPEN_WITHOUT_CONSENT = ["/consent", "/settings"];

/** Loads /me and routes students through the required order: consent → onboarding → assessment. */
export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = React.useState<Me | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const router = useRouter();
  const path = usePathname();

  const onError = React.useCallback((e: unknown) => {
    if (e instanceof ApiError && e.status === 401) router.replace(`/login?next=${encodeURIComponent(path)}`);
    else setError(e instanceof Error ? e.message : "Could not load your account.");
  }, [router, path]);

  const refresh = React.useCallback(async () => {
    try { setMe(await api<Me>("/me")); setError(null); } catch (e) { onError(e); }
  }, [onError]);

  React.useEffect(() => {
    let alive = true;
    api<Me>("/me").then((m) => { if (alive) { setMe(m); setError(null); } }, (e) => { if (alive) onError(e); });
    return () => { alive = false; };
  }, [onError]);

  React.useEffect(() => {
    if (!me) return;
    if (!me.processing_allowed && !OPEN_WITHOUT_CONSENT.includes(path)) router.replace("/consent");
    else if (me.processing_allowed && !me.onboarded && path !== "/onboarding" && !OPEN_WITHOUT_CONSENT.includes(path)) router.replace("/onboarding");
  }, [me, path, router]);

  if (error) {
    return <div className="grid min-h-[60vh] place-items-center p-8 text-center text-sm text-muted" role="alert">{error}<br />Is the API running at {process.env.NEXT_PUBLIC_API_URL}?</div>;
  }
  return <Ctx.Provider value={{ me, refresh }}>{children}</Ctx.Provider>;
}

export const useSession = () => React.useContext(Ctx);
