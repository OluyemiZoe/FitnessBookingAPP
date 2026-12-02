const COMMON = {
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round",
  strokeLinejoin: "round"
};

const SHAPES = {
  calendar: (
    <>
      <rect x="3" y="5" width="18" height="16" rx="3" />
      <line x1="3" y1="10" x2="21" y2="10" />
      <line x1="8" y1="3" x2="8" y2="7" />
      <line x1="16" y1="3" x2="16" y2="7" />
    </>
  ),
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <polyline points="12,7 12,12 15.5,14" />
    </>
  ),
  check: (
    <>
      <circle cx="12" cy="12" r="9" />
      <polyline points="8,12.5 11,15.5 16,9" />
    </>
  ),
  users: (
    <>
      <circle cx="9" cy="8" r="3.5" />
      <path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6" />
      <circle cx="17.5" cy="9" r="2.5" />
      <path d="M17 14.2c2.7.2 4.5 2.1 4.5 4.8" />
    </>
  ),
  list: (
    <>
      <line x1="8" y1="6" x2="20" y2="6" />
      <line x1="8" y1="12" x2="20" y2="12" />
      <line x1="8" y1="18" x2="20" y2="18" />
      <circle cx="4" cy="6" r="1" />
      <circle cx="4" cy="12" r="1" />
      <circle cx="4" cy="18" r="1" />
    </>
  ),
  phone: (
    <>
      <rect x="7" y="2" width="10" height="20" rx="2.5" />
      <line x1="11" y1="18" x2="13" y2="18" />
    </>
  ),
  watch: (
    <>
      <rect x="7" y="6" width="10" height="12" rx="3" />
      <path d="M9 6 L10 2 H14 L15 6" />
      <path d="M9 18 L10 22 H14 L15 18" />
    </>
  ),
  pulse: <polyline points="2,12 7,12 10,4 14,20 17,12 22,12" />,
  dumbbell: (
    <>
      <line x1="7" y1="12" x2="17" y2="12" />
      <rect x="3" y="8" width="4" height="8" rx="1.5" />
      <rect x="17" y="8" width="4" height="8" rx="1.5" />
    </>
  )
};

export default function Icon({ name, className = "h-5 w-5" }) {
  // Grows slightly when the icon (or the button / card containing it, marked
  // "group") is hovered.
  return (
    <svg
      viewBox="0 0 24 24"
      className={`${className} transition-transform duration-200 group-hover:scale-110`}
      aria-hidden="true"
      {...COMMON}
    >
      {SHAPES[name]}
    </svg>
  );
}
