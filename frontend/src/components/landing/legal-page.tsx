import Link from "next/link";
import { Logo } from "@/components/app/logo";

export function LegalPage({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-8">
      <Link href="/" className="mb-10 inline-flex items-center gap-2"><Logo className="h-8 w-8" /><span className="font-semibold">Adhyay</span></Link>
      <article className="rounded-[var(--radius-shell)] bg-shell p-8 shadow-[var(--shadow-shell)] sm:p-12 [&_h2]:mt-8 [&_h2]:text-lg [&_h2]:font-semibold [&_li]:mt-1 [&_p]:mt-3 [&_p]:leading-relaxed [&_ul]:mt-2 [&_ul]:list-disc [&_ul]:pl-5">
        <p className="mb-4 rounded-2xl bg-[#fff4e2] px-4 py-3 text-sm text-[#8a4b00]">Draft for legal review — not yet approved by counsel. Placeholders in [brackets] must be completed before launch.</p>
        <h1 className="font-serif text-[32px] font-semibold">{title}</h1>
        {children}
      </article>
    </div>
  );
}
