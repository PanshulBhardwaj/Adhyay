"use client";

import { motion } from "framer-motion";
import { BookOpen, ClipboardCheck, FilePlus2, History, LayoutGrid, Radar, Settings, Target } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { AssistantOrb } from "@/components/app/assistant";
import { Logo } from "@/components/app/logo";
import { cn } from "@/lib/utils";

export const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutGrid },
  { href: "/profile", label: "My Learning Profile", icon: Radar },
  { href: "/materials", label: "Study Materials", icon: BookOpen },
  { href: "/generate", label: "Generate Study PDF", icon: FilePlus2 },
  { href: "/practice", label: "Practice", icon: Target },
  { href: "/assessments", label: "Assessments", icon: ClipboardCheck },
  { href: "/history", label: "History", icon: History },
];

function isActive(path: string, href: string) {
  return path === href || path.startsWith(href + "/") || (href === "/history" && path.startsWith("/documents"));
}

function NavItem({ href, label, icon: Icon, path }: { href: string; label: string; icon: typeof LayoutGrid; path: string }) {
  const active = isActive(path, href);
  return (
    <Link href={href} aria-label={label} aria-current={active ? "page" : undefined} title={label}
      className="group relative grid h-12 w-12 place-items-center rounded-2xl">
      {active && <motion.span layoutId="nav-active" className="absolute inset-0 rounded-2xl bg-ink shadow-[0_10px_24px_-10px_rgba(0,0,0,0.6)]" transition={{ type: "spring", stiffness: 380, damping: 32 }} />}
      <Icon className={cn("relative h-[21px] w-[21px] transition-colors", active ? "text-white" : "text-[#8e8e93] group-hover:text-ink")} strokeWidth={2} aria-hidden />
      <span className="pointer-events-none absolute left-full ml-3 hidden whitespace-nowrap rounded-xl bg-ink px-2.5 py-1 text-xs text-white opacity-0 shadow-lg transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100 lg:block">{label}</span>
    </Link>
  );
}

export function Sidebar() {
  const path = usePathname();
  return (
    <nav aria-label="Main" className="hidden w-[96px] flex-none flex-col items-center py-7 md:flex">
      <Link href="/dashboard" aria-label="Adhyay home" className="mb-14"><Logo className="h-9 w-9" /></Link>
      <div className="flex flex-1 flex-col items-center gap-3">
        {NAV.map((n) => <NavItem key={n.href} {...n} path={path} />)}
        <div className="my-2 h-px w-7 bg-line" aria-hidden />
        <NavItem href="/settings" label="Settings" icon={Settings} path={path} />
      </div>
      <AssistantOrb />
    </nav>
  );
}

export function MobileNav() {
  const path = usePathname();
  const items = [NAV[0], NAV[1], NAV[3], NAV[4], NAV[6]];
  return (
    <nav aria-label="Main" className="fixed inset-x-3 bottom-3 z-40 flex items-center justify-around rounded-[26px] border border-line bg-shell/95 px-2 py-2 shadow-[var(--shadow-shell)] backdrop-blur md:hidden">
      {items.map((n) => {
        const active = isActive(path, n.href);
        return (
          <Link key={n.href} href={n.href} aria-label={n.label} aria-current={active ? "page" : undefined}
            className={cn("grid h-11 w-11 place-items-center rounded-2xl transition-colors", active ? "bg-ink text-white" : "text-[#8e8e93]")}>
            <n.icon className="h-5 w-5" aria-hidden />
          </Link>
        );
      })}
    </nav>
  );
}
