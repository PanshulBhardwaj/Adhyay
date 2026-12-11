"use client";

import { MotionConfig } from "framer-motion";
import { ToastProvider } from "@/components/ui/toast";

export function Providers({ children }: { children: React.ReactNode }) {
  // reducedMotion="user" makes every framer-motion animation honour prefers-reduced-motion.
  return (
    <MotionConfig reducedMotion="user" transition={{ type: "spring", stiffness: 260, damping: 30 }}>
      <ToastProvider>{children}</ToastProvider>
    </MotionConfig>
  );
}
