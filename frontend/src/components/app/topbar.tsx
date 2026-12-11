"use client";

import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { AnimatePresence, motion } from "framer-motion";
import { Atom, Bell, FlaskConical, LogOut, Search, Settings, Sigma, User } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import * as React from "react";
import { Logo } from "@/components/app/logo";
import { useSession } from "@/components/app/session";
import { api } from "@/lib/api";
import { supabase } from "@/lib/supabase/client";
import type { DocumentItem, Material } from "@/lib/types";
import { formatDate } from "@/lib/utils";

const SUBJECTS = [
  { key: "physics", label: "Physics", icon: Atom },
  { key: "chemistry", label: "Chemistry", icon: FlaskConical },
  { key: "mathematics", label: "Maths", icon: Sigma },
];

function SearchBox() {
  const [q, setQ] = React.useState("");
  const [items, setItems] = React.useState<{ label: string; sub: string; href: string }[] | null>(null);
  const [open, setOpen] = React.useState(false);
  const router = useRouter();

  async function ensureLoaded() {
    if (items) return;
    try {
      const [mats, docs] = await Promise.all([api<Material[]>("/materials"), api<DocumentItem[]>("/documents")]);
      setItems([
        ...docs.map((d) => ({ label: d.title, sub: `Study document · ${formatDate(d.created_at)}`, href: `/documents/${d.id}` })),
        ...mats.map((m) => ({ label: m.chapter, sub: `Uploaded material · ${m.filename}`, href: `/materials` })),
      ]);
    } catch { setItems([]); }
  }
  const results = (items ?? []).filter((i) => q && (i.label + i.sub).toLowerCase().includes(q.toLowerCase())).slice(0, 6);

  return (
    <div className="relative w-full max-w-sm">
      <label htmlFor="global-search" className="sr-only">Search chapters and documents</label>
      <Search className="pointer-events-none absolute left-0 top-1/2 h-[18px] w-[18px] -translate-y-1/2 text-muted" aria-hidden />
      <input id="global-search" value={q} onChange={(e) => { setQ(e.target.value); setOpen(true); }} onFocus={() => { void ensureLoaded(); setOpen(true); }}
        onBlur={() => setTimeout(() => setOpen(false), 150)} placeholder="Search chapters or documents…" autoComplete="off"
        role="combobox" aria-expanded={open && results.length > 0} aria-controls="search-results"
        className="h-10 w-full bg-transparent pl-8 text-[15px] text-ink placeholder:text-muted focus:outline-none" />
      <AnimatePresence>
        {open && results.length > 0 && (
          <motion.ul id="search-results" role="listbox" initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -4 }}
            className="absolute left-0 top-12 z-30 w-full overflow-hidden rounded-2xl border border-line bg-white py-1 shadow-[var(--shadow-shell)]">
            {results.map((r) => (
              <li key={r.href + r.label} role="option" aria-selected={false}>
                <button onMouseDown={() => router.push(r.href)} className="block w-full px-4 py-2.5 text-left hover:bg-card-tint">
                  <span className="block text-sm text-ink">{r.label}</span><span className="block text-xs text-muted">{r.sub}</span>
                </button>
              </li>
            ))}
          </motion.ul>
        )}
      </AnimatePresence>
    </div>
  );
}

function Notifications() {
  const [docs, setDocs] = React.useState<DocumentItem[] | null>(null);
  const recent = (docs ?? []).filter((d) => ["ready", "failed", "processing"].includes(d.generation_status)).slice(0, 5);
  return (
    <DropdownMenu.Root onOpenChange={(o) => o && api<DocumentItem[]>("/documents").then(setDocs).catch(() => setDocs([]))}>
      <DropdownMenu.Trigger aria-label="Notifications" className="relative grid h-10 w-10 place-items-center rounded-full text-ink hover:bg-black/5">
        <Bell className="h-5 w-5" aria-hidden />
      </DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content align="end" sideOffset={8} className="z-50 w-80 rounded-2xl border border-line bg-white p-2 shadow-[var(--shadow-shell)] data-[state=open]:animate-in">
          <p className="px-3 py-2 text-xs font-medium uppercase tracking-wide text-muted">Document updates</p>
          {docs === null ? <p className="px-3 py-3 text-sm text-muted">Loading…</p> : recent.length === 0 ? <p className="px-3 py-3 text-sm text-muted">Nothing new yet.</p> :
            recent.map((d) => (
              <DropdownMenu.Item key={d.id} asChild>
                <Link href={`/documents/${d.id}`} className="block rounded-xl px-3 py-2 text-sm outline-none hover:bg-card-tint focus:bg-card-tint">
                  <span className="block text-ink">{d.chapter}</span>
                  <span className="block text-xs text-muted">{d.generation_status === "ready" ? "Ready to download" : d.generation_status === "failed" ? "Generation failed — retry available" : "Generating…"} · {formatDate(d.created_at)}</span>
                </Link>
              </DropdownMenu.Item>
            ))}
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  );
}

function ProfileMenu() {
  const { me } = useSession();
  const router = useRouter();
  return (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger aria-label="Account menu" className="grid h-10 w-10 place-items-center rounded-full bg-card-tint text-sm font-semibold uppercase text-ink hover:bg-track">
        {me?.email?.[0] ?? <User className="h-4 w-4" aria-hidden />}
      </DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content align="end" sideOffset={8} className="z-50 w-60 rounded-2xl border border-line bg-white p-2 shadow-[var(--shadow-shell)]">
          <p className="truncate px-3 py-2 text-xs text-muted">{me?.email}</p>
          <DropdownMenu.Item asChild><Link href="/settings" className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm outline-none hover:bg-card-tint focus:bg-card-tint"><Settings className="h-4 w-4" aria-hidden />Settings & privacy</Link></DropdownMenu.Item>
          <DropdownMenu.Item onSelect={async () => { await supabase().auth.signOut(); router.replace("/login"); }}
            className="flex cursor-pointer items-center gap-2 rounded-xl px-3 py-2 text-sm outline-none hover:bg-card-tint focus:bg-card-tint"><LogOut className="h-4 w-4" aria-hidden />Log out</DropdownMenu.Item>
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  );
}

export function Topbar() {
  return (
    <header className="flex items-center gap-4 px-5 pb-2 pt-5 sm:gap-6 sm:px-8 sm:pt-7 md:pl-2">
      <Link href="/dashboard" aria-label="Adhyay home" className="flex-none md:hidden"><Logo className="h-9 w-9" /></Link>
      <SearchBox />
      <div className="ml-auto flex items-center gap-1 sm:gap-2">
        <div className="mr-2 hidden items-center lg:flex">
          {SUBJECTS.map((s, i) => (
            <React.Fragment key={s.key}>
              {i > 0 && <span className="mx-1 h-5 w-px bg-line" aria-hidden />}
              <Link href={`/history?subject=${s.key}`} className="flex items-center gap-2 rounded-full px-3 py-2 text-[15px] font-medium text-ink hover:bg-black/5">
                <s.icon className="h-[18px] w-[18px] text-muted" aria-hidden />{s.label}
              </Link>
            </React.Fragment>
          ))}
        </div>
        <Notifications />
        <ProfileMenu />
      </div>
    </header>
  );
}
