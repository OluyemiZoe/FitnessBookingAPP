// Simple, friendly pictograms of people exercising. They are the built-in
// "photos": a real picture dropped into public/images/ replaces them.

const POSES = {
  yoga: (
    <>
      <circle cx="100" cy="38" r="14" fill="currentColor" stroke="none" />
      <path d="M100 60 V118" />
      <path d="M100 72 L90 28" />
      <path d="M100 72 L110 28" />
      <path d="M100 118 V182" />
      <path d="M100 118 L142 140 L104 156" />
    </>
  ),
  run: (
    <>
      <circle cx="122" cy="38" r="14" fill="currentColor" stroke="none" />
      <path d="M112 58 L98 112" />
      <path d="M110 72 L138 90 L152 70" />
      <path d="M108 74 L84 90 L66 78" />
      <path d="M98 112 L126 138 L112 180" />
      <path d="M98 112 L70 140 L40 148" />
    </>
  ),
  lift: (
    <>
      <circle cx="100" cy="56" r="14" fill="currentColor" stroke="none" />
      <path d="M100 74 V128" />
      <path d="M100 88 L70 50" />
      <path d="M100 88 L130 50" />
      <path d="M34 46 H166" />
      <path d="M44 28 V64" />
      <path d="M156 28 V64" />
      <path d="M100 128 L80 182" />
      <path d="M100 128 L120 182" />
    </>
  ),
  stretch: (
    <>
      <circle cx="122" cy="48" r="14" fill="currentColor" stroke="none" />
      <path d="M92 132 Q88 92 112 66" />
      <path d="M108 74 Q80 40 52 52" />
      <path d="M96 100 L72 118 L90 128" />
      <path d="M92 132 L72 184" />
      <path d="M92 132 L116 184" />
    </>
  )
};

export default function FitnessFigure({ pose = "yoga", className = "" }) {
  return (
    <svg viewBox="0 0 200 200" className={className} aria-hidden="true">
      <g
        fill="none"
        stroke="currentColor"
        strokeWidth="12"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        {POSES[pose] || POSES.yoga}
      </g>
    </svg>
  );
}
