import { Link } from "react-router-dom";

import { greeting } from "../../utils/format";
import FitnessFigure from "../illustrations/FitnessFigure";

/** The big gradient greeting at the top of every dashboard. */
export default function DashboardHero({ name, message, action }) {
  return (
    <section className="relative overflow-hidden rounded-3xl bg-linear-to-br from-violet-700 via-purple-600 to-fuchsia-500 p-6 text-white shadow-xl shadow-violet-300/50 sm:p-8">
      <div className="absolute -top-12 -right-12 h-48 w-48 rounded-full bg-white/10" />
      <div className="absolute right-24 -bottom-16 h-40 w-40 rounded-full bg-white/10" />

      <FitnessFigure
        pose="run"
        className="pointer-events-none absolute right-6 bottom-0 hidden h-44 w-44 text-white/25 md:block"
      />

      <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm text-white/80">{greeting()},</p>
          <h1 className="text-2xl font-bold sm:text-3xl">{name}</h1>
          <p className="mt-2 max-w-md text-sm text-white/85">{message}</p>
        </div>

        {action && (
          <Link
            to={action.to}
            className="inline-flex items-center justify-center rounded-full bg-white px-5 py-2.5 text-sm font-semibold text-violet-700 shadow-md transition duration-200 hover:-translate-y-0.5 hover:bg-violet-50 hover:shadow-lg active:scale-95"
          >
            {action.label}
          </Link>
        )}
      </div>
    </section>
  );
}
