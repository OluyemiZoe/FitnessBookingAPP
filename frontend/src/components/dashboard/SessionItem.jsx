import { dayNumber, monthShort } from "../../utils/format";
import StatusBadge from "../bookings/StatusBadge";

/** One booking as a row: date chip, title, subtitle and status. */
export default function SessionItem({ booking, title, subtitle }) {
  return (
    <li className="flex items-center gap-4 rounded-2xl bg-violet-50/60 p-3 transition duration-200 hover:bg-violet-100/70 hover:shadow-sm">
      <div className="flex h-14 w-14 shrink-0 flex-col items-center justify-center rounded-2xl bg-white text-violet-700 shadow-sm">
        <span className="text-lg leading-none font-bold">{dayNumber(booking.booking_date)}</span>
        <span className="text-[10px] font-semibold tracking-wide uppercase">
          {monthShort(booking.booking_date)}
        </span>
      </div>

      <div className="min-w-0 flex-1">
        <p className="truncate font-semibold text-slate-900">{title}</p>
        {subtitle && <p className="truncate text-xs text-slate-500">{subtitle}</p>}
      </div>

      <StatusBadge status={booking.status} />
    </li>
  );
}
