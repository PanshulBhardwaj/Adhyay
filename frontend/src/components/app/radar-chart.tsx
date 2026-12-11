"use client";

import { motion } from "framer-motion";
import { useId } from "react";
import { DIM_ORDER, DIM_SHORT, type Dim } from "@/lib/types";

/** Six-dimension radar in the style of the reference: faint hexagonal rings, axis spokes ending in small
 *  arrowheads, an electric-blue outline and a cyan→blue radial fill. Values are real 0–100 scores. */
export function RadarChart({ scores, size = 340, highlight }: { scores: Record<Dim, number>; size?: number; highlight?: Dim[] }) {
  const gid = useId().replace(/:/g, "");
  const cx = size / 2, cy = size / 2, r = size * 0.36;
  const pad = 64; // room for axis labels inside the SVG box
  const angle = (i: number) => -Math.PI / 2 + (i * 2 * Math.PI) / DIM_ORDER.length;
  const pt = (i: number, v: number) => [cx + Math.cos(angle(i)) * r * v, cy + Math.sin(angle(i)) * r * v] as const;
  const ring = (f: number) => DIM_ORDER.map((_, i) => pt(i, f).join(",")).join(" ");
  const poly = DIM_ORDER.map((d, i) => pt(i, Math.max(0.04, (scores[d] ?? 0) / 100)).join(",")).join(" ");
  const summary = DIM_ORDER.map((d) => `${DIM_SHORT[d]} ${Math.round(scores[d] ?? 0)}`).join(", ");

  return (
    <figure className="relative mx-auto w-full" style={{ maxWidth: size + 96 }}>
      <svg viewBox={`${-pad} ${-pad / 3} ${size + 2 * pad} ${size + (2 * pad) / 3}`} role="img" aria-label={`Learning profile scores out of 100: ${summary}`} className="h-auto w-full overflow-visible">
        <defs>
          <radialGradient id={`fill-${gid}`} cx="50%" cy="58%" r="60%">
            <stop offset="0%" stopColor="#1a2bff" stopOpacity="0.95" />
            <stop offset="45%" stopColor="#22c3ff" stopOpacity="0.85" />
            <stop offset="100%" stopColor="#ffffff" stopOpacity="0.15" />
          </radialGradient>
          <marker id={`arrow-${gid}`} viewBox="0 0 6 6" refX="3" refY="3" markerWidth="5" markerHeight="5" orient="auto">
            <path d="M0,0 L6,3 L0,6 z" fill="#1a2bff" />
          </marker>
        </defs>
        {[0.25, 0.5, 0.75, 1].map((f) => <polygon key={f} points={ring(f)} fill="none" stroke="rgba(20,20,20,0.07)" strokeWidth={1} />)}
        {DIM_ORDER.map((_, i) => {
          const [x, y] = pt(i, 1.08);
          return <line key={i} x1={cx} y1={cy} x2={x} y2={y} stroke="#1a2bff" strokeOpacity={0.55} strokeWidth={1} markerEnd={`url(#arrow-${gid})`} />;
        })}
        <motion.polygon points={poly} fill={`url(#fill-${gid})`} style={{ transformOrigin: `${cx}px ${cy}px` }}
          initial={{ scale: 0, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }} />
        <motion.polygon points={poly} fill="none" stroke="#1a2bff" strokeWidth={2} strokeLinejoin="round" style={{ transformOrigin: `${cx}px ${cy}px` }}
          initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }} />
        {DIM_ORDER.map((d, i) => {
          const [x, y] = pt(i, 1.24);
          const anchor = Math.abs(x - cx) < 4 ? "middle" : x > cx ? "start" : "end";
          const hl = highlight?.includes(d);
          const dy = anchor === "middle" ? (y < cy ? -14 : 6) : 0; // keep top/bottom labels clear of the spokes
          return (
            <g key={d}>
              <text x={x} y={y + dy} textAnchor={anchor} dominantBaseline="middle" className="fill-ink text-[13px]" fontWeight={hl ? 600 : 400}>{DIM_SHORT[d]}</text>
              <text x={x} y={y + dy + 16} textAnchor={anchor} dominantBaseline="middle" className="fill-muted text-[11px] tabular-nums">{Math.round(scores[d] ?? 0)}</text>
            </g>
          );
        })}
      </svg>
      <table className="sr-only">
        <caption>Learning profile scores</caption>
        <tbody>{DIM_ORDER.map((d) => <tr key={d}><th>{DIM_SHORT[d]}</th><td>{Math.round(scores[d] ?? 0)}</td></tr>)}</tbody>
      </table>
    </figure>
  );
}
