import { categoryFor, classImageUrl } from "../../utils/classCategory";
import { cx, formatDays, formatTimeRange, relativeDay } from "../../utils/format";
import FitnessFigure from "../illustrations/FitnessFigure";
import CoverImage from "../illustrations/CoverImage";
import Button from "../ui/Button";
import Icon from "../ui/Icon";

function SeatsLeft({ availability }) {
  if (!availability) return null;

  if (!availability.session_date) {
    return <p className="text-sm text-slate-500">No upcoming session</p>;
  }

  const { available, capacity, booked, session_date: sessionDate } = availability;

  const full = available === 0;
  const low = !full && available <= Math.ceil(capacity * 0.25);
  const filled = capacity ? Math.min(100, Math.round((booked / capacity) * 100)) : 0;

  return (
    <div>
      <div className="flex items-baseline justify-between text-sm">
        <span
          className={cx(
            "font-semibold",
            full ? "text-red-600" : low ? "text-amber-600" : "text-emerald-700"
          )}
        >
          {full ? "Fully booked" : `${available} of ${capacity} seats left`}
        </span>
        <span className="text-xs text-slate-500">{relativeDay(sessionDate)}</span>
      </div>

      <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-violet-100">
        <div
          className={cx(
            "h-full rounded-full transition-all duration-500",
            full ? "bg-red-500" : low ? "bg-amber-500" : "bg-linear-to-r from-violet-500 to-fuchsia-500"
          )}
          style={{ width: `${filled}%` }}
        />
      </div>
    </div>
  );
}

/** One class: picture, time, instructor, live seats for its next session. */
export default function ClassCard({ fitnessClass, instructorName, availability, action }) {
  const category = categoryFor(fitnessClass.title);
  const time = formatTimeRange(fitnessClass.start_time, fitnessClass.end_time);

  return (
    <div className="group flex flex-col overflow-hidden rounded-3xl bg-white shadow-sm shadow-violet-200/40 ring-1 ring-violet-100 transition duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-violet-300/40 motion-reduce:transform-none">
      <div className="relative h-40 overflow-hidden">
        <CoverImage
          src={classImageUrl(fitnessClass.title)}
          alt={fitnessClass.title}
          className="h-full w-full transition duration-500 group-hover:scale-105"
        >
          <div
            className={cx(
              "flex h-full w-full items-end justify-center bg-linear-to-br text-white/90",
              category.gradient
            )}
          >
            <FitnessFigure
              pose={category.pose}
              className="h-36 w-36 transition duration-500 group-hover:scale-110"
            />
          </div>
        </CoverImage>

        {time && (
          <span className="absolute top-3 left-3 inline-flex items-center gap-1.5 rounded-full bg-white/90 px-3 py-1 text-xs font-semibold text-violet-700 shadow-sm backdrop-blur">
            <Icon name="clock" className="h-3.5 w-3.5" />
            {time}
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col gap-4 p-5">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">{fitnessClass.title}</h3>
          <p className="mt-0.5 text-sm text-slate-600">
            {instructorName ? `With ${instructorName}` : "Instructor to be announced"}
          </p>
          <p className="mt-1 text-xs font-medium text-violet-600">{formatDays(fitnessClass.days_of_week)}</p>
        </div>

        <SeatsLeft availability={availability} />

        {action && (
          <Button onClick={action.onClick} variant={action.variant || "primary"} className="mt-auto">
            {action.label}
          </Button>
        )}
      </div>
    </div>
  );
}
