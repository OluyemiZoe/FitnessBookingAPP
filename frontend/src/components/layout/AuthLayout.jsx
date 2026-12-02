import CoverImage from "../illustrations/CoverImage";
import FitnessFigure from "../illustrations/FitnessFigure";

/** Two-column shell for the login and sign-up pages. */
export default function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <div className="mx-auto grid max-w-5xl items-center gap-10 py-4 md:grid-cols-2">
      <div className="relative hidden min-h-[30rem] overflow-hidden rounded-3xl bg-linear-to-br from-violet-700 via-purple-600 to-fuchsia-500 p-10 text-white shadow-xl shadow-violet-300/50 md:block">
        {/* A photo at public/images/hero.jpg replaces the illustrated figures. */}
        <CoverImage src="/images/hero.jpg" alt="" className="absolute inset-0 h-full w-full">
          <div className="absolute inset-x-0 bottom-0 flex items-end justify-center gap-1 pb-4 text-white/85">
            <FitnessFigure pose="stretch" className="h-36 w-36" />
            <FitnessFigure pose="run" className="h-44 w-44" />
            <FitnessFigure pose="lift" className="h-36 w-36" />
          </div>
        </CoverImage>
        <div className="absolute inset-0 bg-linear-to-br from-violet-800/70 via-purple-700/50 to-fuchsia-600/50" />

        <div className="absolute -top-16 -right-16 h-56 w-56 rounded-full bg-white/10" />
        <div className="absolute -bottom-24 -left-10 h-72 w-72 rounded-full bg-white/10" />
        <div className="absolute right-10 bottom-32 h-20 w-20 rounded-full bg-fuchsia-300/30" />

        <p className="relative text-sm font-semibold tracking-widest uppercase text-white/80">
          Fitness Booking
        </p>
        <h2 className="relative mt-4 text-4xl leading-tight font-bold">
          Fitness you
          <br />
          wanna have.
        </h2>
        <p className="relative mt-4 max-w-xs text-sm text-white/80">
          Pick a class, choose your day and reserve your seat in seconds.
        </p>

      </div>

      <div className="mx-auto w-full max-w-sm">
        <h1 className="text-3xl font-bold text-slate-900">{title}</h1>
        {subtitle && <p className="mt-1 mb-6 text-sm text-slate-600">{subtitle}</p>}
        {!subtitle && <div className="mb-6" />}

        {children}

        {footer && <p className="mt-4 text-center text-sm text-slate-600">{footer}</p>}
      </div>
    </div>
  );
}
