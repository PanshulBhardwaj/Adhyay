"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import { Logo } from "@/components/app/logo";

export function AuthCard({ title, subtitle, children, footer }: { title: string; subtitle?: string; children: React.ReactNode; footer?: React.ReactNode }) {
  return (
    <main className="grid min-h-dvh place-items-center px-4 py-10">
      <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
        className="w-full max-w-md rounded-[var(--radius-shell)] bg-shell p-8 shadow-[var(--shadow-shell)] sm:p-10">
        <Link href="/" aria-label="Adhyay home" className="mb-8 inline-flex items-center gap-2"><Logo className="h-8 w-8" /><span className="font-semibold">Adhyay</span></Link>
        <h1 className="font-serif text-[28px] font-semibold tracking-[-0.01em]">{title}</h1>
        {subtitle && <p className="mt-1.5 text-[15px] text-muted">{subtitle}</p>}
        <div className="mt-7">{children}</div>
        {footer && <div className="mt-6 text-center text-sm text-muted">{footer}</div>}
      </motion.div>
    </main>
  );
}
