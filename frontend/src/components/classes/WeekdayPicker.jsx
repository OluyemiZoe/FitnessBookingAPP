import { WEEKDAY_SHORT, cx } from "../../utils/format";

/** Seven toggle buttons. No day selected means the class runs every day. */
export default function WeekdayPicker({ value, onChange }) {
  function toggle(day) {
    onChange(value.includes(day) ? value.filter((d) => d !== day) : [...value, day].sort());
  }

  return (
    <div>
      <p className="mb-1 block text-sm font-medium text-slate-700">Runs on</p>

      <div className="flex flex-wrap gap-2">
        {WEEKDAY_SHORT.map((label, day) => {
          const on = value.includes(day);

          return (
            <button
              key={label}
              type="button"
              aria-pressed={on}
              onClick={() => toggle(day)}
              className={cx(
                "rounded-full px-3 py-1.5 text-sm font-medium ring-1 ring-inset transition duration-200 hover:-translate-y-0.5",
                on
                  ? "bg-violet-600 text-white ring-violet-600"
                  : "bg-white text-slate-600 ring-slate-300 hover:bg-violet-50"
              )}
            >
              {label}
            </button>
          );
        })}
      </div>

      <p className="mt-1 text-xs text-slate-500">
        {value.length === 0 ? "No day selected: runs every day." : "Only on the selected days."}
      </p>
    </div>
  );
}
