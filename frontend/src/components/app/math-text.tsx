"use client";

import ReactMarkdown from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkMath from "remark-math";
import { cn } from "@/lib/utils";

/** Markdown + KaTeX. Raw HTML is never rendered (react-markdown escapes it by default; no rehype-raw),
 *  links and images are stripped, and KaTeX runs with trust disabled. */
export function MathText({ children, className, inline }: { children: string; className?: string; inline?: boolean }) {
  return (
    <div className={cn("prose-study", inline && "[&>p]:m-0 [&>p]:inline", className)}>
      <ReactMarkdown remarkPlugins={[remarkMath]} rehypePlugins={[[rehypeKatex, { trust: false, strict: "ignore", throwOnError: false }]]}
        disallowedElements={["a", "img", "iframe", "script", "style"]} unwrapDisallowed>
        {children}
      </ReactMarkdown>
    </div>
  );
}
