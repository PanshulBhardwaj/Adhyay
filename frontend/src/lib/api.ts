"use client";

import { supabase } from "@/lib/supabase/client";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

async function token(): Promise<string | null> {
  const { data } = await supabase().auth.getSession();
  return data.session?.access_token ?? null;
}

function parseError(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown })?.detail;
  if (typeof detail === "string") return new ApiError(status, "error", detail);
  if (detail && typeof detail === "object") {
    const d = detail as { code?: string; message?: string };
    return new ApiError(status, d.code ?? "error", d.message ?? "Something went wrong.");
  }
  if (status === 429) return new ApiError(status, "rate_limited", "Too many requests. Please wait a moment.");
  return new ApiError(status, "error", status >= 500 ? "The server had a problem. Please try again." : "Request failed.");
}

export async function api<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const t = await token();
  if (t) headers.set("authorization", `Bearer ${t}`);
  let body = init.body;
  if (init.json !== undefined) {
    headers.set("content-type", "application/json");
    body = JSON.stringify(init.json);
  }
  const res = await fetch(`${BASE}${path}`, { ...init, headers, body, cache: "no-store" });
  if (!res.ok) {
    let parsed: unknown = null;
    try { parsed = await res.json(); } catch { /* ignore */ }
    throw parseError(res.status, parsed);
  }
  const type = res.headers.get("content-type") ?? "";
  if (type.includes("application/json")) return (await res.json()) as T;
  return (await res.blob()) as unknown as T;
}

/** Upload with real byte-level progress (fetch has no upload progress events). */
export async function uploadWithProgress<T>(path: string, form: FormData, onProgress: (fraction: number) => void): Promise<T> {
  const t = await token();
  return new Promise<T>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${BASE}${path}`);
    if (t) xhr.setRequestHeader("authorization", `Bearer ${t}`);
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded / e.total);
    xhr.onload = () => {
      let parsed: unknown = null;
      try { parsed = JSON.parse(xhr.responseText); } catch { /* ignore */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(parsed as T);
      else reject(parseError(xhr.status, parsed));
    };
    xhr.onerror = () => reject(new ApiError(0, "network", "Network error — check your connection."));
    xhr.send(form);
  });
}

/** Downloads either stream a PDF (dev storage) or return a short-lived signed URL (Supabase storage). */
export async function downloadFile(path: string, filename: string): Promise<void> {
  const result = await api<Blob | { url: string }>(path);
  let href: string;
  if (result instanceof Blob) href = URL.createObjectURL(result);
  else href = result.url;
  const a = document.createElement("a");
  a.href = href;
  a.download = filename;
  a.rel = "noopener";
  document.body.appendChild(a);
  a.click();
  a.remove();
  if (result instanceof Blob) setTimeout(() => URL.revokeObjectURL(href), 10_000);
}
