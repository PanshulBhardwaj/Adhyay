import Link from "next/link";
import { Logo } from "@/components/app/logo";
import { Hero, Preview, Workflow } from "@/components/landing/sections";

export default function LandingPage() {
  return (
    <div className="mx-auto max-w-[1280px] px-4 sm:px-8">
      <header className="flex items-center justify-between py-6">
        <Link href="/" className="flex items-center gap-2" aria-label="Adhyay home"><Logo className="h-8 w-8" /><span className="text-[17px] font-semibold">Adhyay</span></Link>
        <nav aria-label="Primary" className="flex items-center gap-1 text-[15px] sm:gap-3">
          <a href="#how-it-works" className="hidden rounded-full px-3 py-2 hover:bg-black/5 sm:block">How it works</a>
          <Link href="/login" className="rounded-full px-3 py-2 hover:bg-black/5">Log in</Link>
          <Link href="/signup" className="rounded-full bg-ink px-4 py-2 font-medium text-white hover:bg-black">Start assessment</Link>
        </nav>
      </header>

      <main>
        <Hero />
        <Preview />

        <section aria-labelledby="problem" className="mx-auto max-w-5xl py-24">
          <h2 id="problem" className="font-serif text-[34px] font-semibold leading-tight tracking-[-0.015em] sm:text-[42px]">The same module doesn&apos;t fit every student.</h2>
          <p className="mt-4 max-w-2xl text-[17px] text-muted">JEE aspirants often study from identical books and coaching modules. But students get stuck in different places — so identical explanations and exercises waste effort.</p>
          <div className="mt-10 grid gap-4 md:grid-cols-3">
            {[
              ["Understands the concept", "…but forgets the formula two weeks later.", "Gets recall tables, flashcards and spaced revision."],
              ["Remembers every formula", "…but freezes when the question is phrased differently.", "Gets worked examples that change one condition at a time."],
              ["Handles standard questions", "…but struggles with unfamiliar multi-concept problems.", "Gets JEE Advanced-style chains and alternative methods."],
            ].map(([a, b, c]) => (
              <div key={a} className="rounded-[var(--radius-card)] border border-line bg-card p-7 shadow-[var(--shadow-card)]">
                <p className="text-lg font-medium">{a}</p><p className="mt-1 text-muted">{b}</p>
                <p className="mt-5 border-t border-line pt-4 text-[15px]">{c}</p>
              </div>
            ))}
          </div>
        </section>

        <Workflow />

        <section aria-labelledby="pdf" className="mx-auto grid max-w-5xl gap-10 py-24 md:grid-cols-2">
          <div>
            <h2 id="pdf" className="font-serif text-[34px] font-semibold leading-tight tracking-[-0.015em]">Your material, enhanced — not replaced.</h2>
            <p className="mt-4 text-[17px] text-muted">The personalised PDF keeps your chapter&apos;s definitions, formulas, notation and examples, then adds teaching built around how you learn. Every block is labelled so you always know where it came from.</p>
            <ul className="mt-6 space-y-3 text-[15px]">
              <li className="flex gap-3"><span className="mt-1 h-fit rounded-full bg-ok-soft px-2.5 py-0.5 text-xs font-medium text-ok">From your PDF</span>Definitions, formulas and examples checked against your upload, with page numbers.</li>
              <li className="flex gap-3"><span className="mt-1 h-fit rounded-full bg-blue-soft px-2.5 py-0.5 text-xs font-medium text-blue">AI explanation</span>Explanations, analogies and worked examples written for your profile.</li>
              <li className="flex gap-3"><span className="mt-1 h-fit whitespace-nowrap rounded-full bg-[#fff4e2] px-2.5 py-0.5 text-xs font-medium text-[#8a4b00]">AI practice</span>Original JEE Main and Advanced questions — never passed off as previous-year papers.</li>
            </ul>
          </div>
          <div className="rounded-[var(--radius-card)] border border-line bg-card p-7 shadow-[var(--shadow-card)]">
            <p className="text-sm font-medium uppercase tracking-wide text-muted">Every answer key is checked</p>
            <ol className="mt-4 space-y-4 text-[15px]">
              <li><b>Calculated.</b> Numerical answers are recomputed with a symbolic maths engine; units are checked.</li>
              <li><b>Re-solved.</b> Conceptual questions are solved again independently without seeing the key.</li>
              <li><b>Removed if they fail.</b> Questions that don&apos;t pass are dropped — you never see them.</li>
            </ol>
            <p className="mt-6 text-sm text-muted">Checks reduce errors but can&apos;t guarantee perfection. If something looks off, compare with your textbook or teacher.</p>
          </div>
        </section>

        <section aria-labelledby="privacy-h" className="mx-auto max-w-5xl rounded-[var(--radius-shell)] bg-shell p-8 shadow-[var(--shadow-shell)] sm:p-12">
          <h2 id="privacy-h" className="font-serif text-[30px] font-semibold tracking-[-0.01em]">Private by design</h2>
          <div className="mt-6 grid gap-6 text-[15px] md:grid-cols-3">
            <p><b className="block">Your files stay yours.</b><span className="text-muted">Stored privately, served only to you, deletable any time — originals and generated documents.</span></p>
            <p><b className="block">No training on your uploads.</b><span className="text-muted">Your documents are used only to build your study material.</span></p>
            <p><b className="block">Guardian consent for under-18s.</b><span className="text-muted">No date of birth at signup. Students under 18 need a parent or guardian to approve.</span></p>
          </div>
        </section>

        <section className="py-24 text-center">
          <h2 className="font-serif text-[34px] font-semibold tracking-[-0.015em]">Find out how you learn best.</h2>
          <p className="mx-auto mt-3 max-w-xl text-[17px] text-muted">About 20 minutes. Your profile is provisional and improves as you practise.</p>
          <Link href="/signup" className="mt-8 inline-flex h-12 items-center rounded-full bg-blue px-7 text-[15px] font-medium text-white shadow-[0_10px_24px_-10px_rgba(26,43,255,0.8)] hover:bg-[#0f1fe0]">Start assessment</Link>
        </section>
      </main>

      <footer className="flex flex-col items-center justify-between gap-3 border-t border-line py-8 text-sm text-muted sm:flex-row">
        <span>© {new Date().getFullYear()} Adhyay</span>
        <nav aria-label="Legal" className="flex gap-5"><Link href="/privacy" className="hover:text-ink">Privacy</Link><Link href="/terms" className="hover:text-ink">Terms</Link></nav>
      </footer>
    </div>
  );
}
