"use client";

import { motion } from "framer-motion";
import { usePathname } from "next/navigation";
import { SessionProvider } from "@/components/app/session";
import { MobileNav, Sidebar } from "@/components/app/sidebar";
import { Topbar } from "@/components/app/topbar";

export function AppShell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  return (
    <SessionProvider>
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-ink focus:px-4 focus:py-2 focus:text-white">Skip to content</a>
      <div className="mx-auto min-h-dvh max-w-[1440px] p-0 sm:p-4 lg:p-8">
        <div className="flex min-h-dvh rounded-none bg-shell sm:min-h-[calc(100dvh-2rem)] sm:rounded-[var(--radius-shell)] sm:shadow-[var(--shadow-shell)] lg:min-h-[calc(100dvh-4rem)]">
          <Sidebar />
          <div className="flex min-w-0 flex-1 flex-col">
            <Topbar />
            <motion.main id="main" key={path} initial={{ opacity: 0.001, y: 6 }} animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }} className="flex-1 px-4 pb-28 pt-4 sm:px-8 md:pb-10 md:pl-2">
              {children}
            </motion.main>
          </div>
        </div>
      </div>
      <MobileNav />
    </SessionProvider>
  );
}