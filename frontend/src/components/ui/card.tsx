"use client";

import { motion, type HTMLMotionProps } from "framer-motion";
import * as React from "react";
import { cn } from "@/lib/utils";

export function Card({ className, delay = 0, interactive, ...props }: HTMLMotionProps<"div"> & { delay?: number; interactive?: boolean }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, delay, ease: [0.22, 1, 0.36, 1] }}
      whileHover={interactive ? { y: -2 } : undefined}
      className={cn("rounded-[var(--radius-card)] border border-line bg-card/90 shadow-[var(--shadow-card)]", className)}
      {...props}
    />
  );
}

export function CardHeader({ title, action, className, as: As = "h2" }: { title: React.ReactNode; action?: React.ReactNode; className?: string; as?: "h1" | "h2" | "h3" }) {
  return (
    <div className={cn("mx-6 flex items-center justify-between gap-3 border-b border-line pb-4 pt-5 sm:mx-8 sm:pt-6", className)}>
      <As className="text-[19px] font-medium tracking-[-0.01em] text-ink sm:text-[21px]">{title}</As>
      {action}
    </div>
  );
}

export function CardBody({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("px-6 py-5 sm:px-8 sm:py-6", className)} {...props} />;
}
