import { useId } from "react";

/** A circular progress meter. `value` is 0 to 1. */
export default function ProgressRing({ value, label, caption, size = 128, stroke = 12 }) {
  const gradientId = `ring-${useId().replace(/:/g, "")}`;

  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(1, value || 0));

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#7c3aed" />
            <stop offset="100%" stopColor="#d946ef" />
          </linearGradient>
        </defs>

        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="#ede9fe" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={`url(#${gradientId})`}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - clamped)}
          className="transition-all duration-700"
        />
      </svg>

      <div className="absolute text-center">
        <p className="text-2xl font-bold text-slate-900">{label}</p>
        {caption && <p className="text-xs text-slate-500">{caption}</p>}
      </div>
    </div>
  );
}
