import { cx, dayNumber, weekdayShort } from "../../utils/format";

/** Seven day buttons; a dot marks days that have something booked. */
export default function WeekStrip({ days, selected, onSelect }) {
  return (
    <div className="grid grid-cols-7 gap-2">
      {days.map((day) => {
        const active = day.iso === selected;

        return (
          <button
            key={day.iso}
            type="button"
            onClick={() => onSelect(day.iso)}
            className={cx(
              "relative flex flex-col items-center rounded-2xl px-1 py-3 text-center transition duration-200 hover:-translate-y-0.5 motion-reduce:transform-none",
              active
                ? "bg-linear-to-b from-violet-600 to-fuchsia-500 text-white shadow-md shadow-violet-300/60"
                : "bg-violet-50 text-slate-700 hover:bg-violet-100"
            )}
            aria-pressed={active}
          >
            <span className={cx("text-xs", active ? "text-white/80" : "text-slate-500")}>
              {weekdayShort(day.iso)}
            </span>
            <span className="text-lg font-bold">{dayNumber(day.iso)}</span>

            <span
              className={cx(
                "mt-1 h-1.5 w-1.5 rounded-full",
                day.count > 0 ? (active ? "bg-white" : "bg-fuchsia-500") : "bg-transparent"
              )}
            />
          </button>
        );
      })}
    </div>
  );
}
