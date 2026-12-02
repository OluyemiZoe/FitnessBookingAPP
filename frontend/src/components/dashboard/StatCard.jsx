import { cx } from "../../utils/format";
import Icon from "../ui/Icon";

/** A small headline number. `tone="gradient"` makes it the highlighted one. */
export default function StatCard({ icon, label, value, hint, tone = "light" }) {
  const gradient = tone === "gradient";

  return (
    <div
      className={cx(
        "group rounded-3xl p-5 shadow-sm transition duration-300 hover:-translate-y-1 hover:shadow-lg motion-reduce:transform-none",
        gradient
          ? "bg-linear-to-br from-violet-700 to-fuchsia-500 text-white shadow-violet-300/60"
          : "bg-white ring-1 ring-violet-100 shadow-violet-200/40"
      )}
    >
      <div
        className={cx(
          "flex h-10 w-10 items-center justify-center rounded-2xl",
          gradient ? "bg-white/20 text-white" : "bg-violet-100 text-violet-600"
        )}
      >
        <Icon name={icon} />
      </div>

      <p className={cx("mt-4 text-3xl font-bold", gradient ? "text-white" : "text-slate-900")}>{value}</p>
      <p className={cx("text-sm font-medium", gradient ? "text-white/90" : "text-slate-700")}>{label}</p>
      {hint && <p className={cx("mt-0.5 text-xs", gradient ? "text-white/70" : "text-slate-500")}>{hint}</p>}
    </div>
  );
}
