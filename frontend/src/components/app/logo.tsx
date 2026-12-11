export function Logo({ className = "h-8 w-8" }: { className?: string }) {
  // Original mark: an open book's spine rising into a spark — "adhyay" means chapter.
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden fill="none">
      <path d="M4 25 L14 13 L18 18 L28 25 Z" fill="#1d1d1f" />
      <path d="M4 25 H28" stroke="#1d1d1f" strokeWidth="2.5" strokeLinecap="round" />
      <path d="M23 4 l1.3 3.2 L27.5 8.5 l-3.2 1.3 L23 13 l-1.3-3.2 L18.5 8.5 l3.2-1.3 Z" fill="#1d1d1f" />
    </svg>
  );
}
