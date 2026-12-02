import { addDays, dayNumber, todayISO, weekdayShort } from "../../utils/format";
import Card from "../ui/Card";

/** Steps per day as bars. Days with no record show as empty. */
export default function ActivityChart({ records, days }) {
  const today = todayISO();
  const byDate = Object.fromEntries(records.map((record) => [record.record_date, record]));

  const series = Array.from({ length: days }, (_, index) => {
    const iso = addDays(today, index - (days - 1));

    return { iso, steps: byDate[iso]?.steps ?? 0 };
  });

  const max = Math.max(1000, ...series.map((point) => point.steps));

  // With many days, label only some of them to avoid crowding.
  const labelEvery = days > 14 ? 5 : 1;

  return (
    <Card>
      <div className="mb-4 flex items-baseline justify-between">
        <h2 className="text-base font-semibold text-slate-900">Steps</h2>
        <span className="text-xs text-slate-500">Last {days} days</span>
      </div>

      <div className="flex h-48 items-end gap-1">
        {series.map((point) => (
          <div key={point.iso} className="flex h-full flex-1 flex-col justify-end" title={`${point.iso}: ${point.steps.toLocaleString()} steps`}>
            <div
              className="w-full rounded-t-lg bg-linear-to-t from-violet-600 to-fuchsia-400 transition duration-200 hover:opacity-70"
              style={{ height: point.steps ? `${Math.max(4, (point.steps / max) * 100)}%` : "2px", opacity: point.steps ? undefined : 0.25 }}
            />
          </div>
        ))}
      </div>

      <div className="mt-2 flex gap-1 text-center text-[10px] text-slate-500">
        {series.map((point, index) => (
          <span key={point.iso} className="flex-1">
            {index % labelEvery === 0 || index === series.length - 1
              ? days <= 7
                ? weekdayShort(point.iso)
                : dayNumber(point.iso)
              : ""}
          </span>
        ))}
      </div>
    </Card>
  );
}
