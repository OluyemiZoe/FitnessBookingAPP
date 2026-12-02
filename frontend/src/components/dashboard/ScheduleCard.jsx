import { useState } from "react";

import { addDays, formatDate, monthYear, todayISO } from "../../utils/format";
import Card from "../ui/Card";
import SessionItem from "./SessionItem";
import WeekStrip from "./WeekStrip";

/**
 * The next seven days. Pick a day to see its sessions.
 * `bookings` should already be limited to active ones.
 */
export default function ScheduleCard({ bookings, titleFor, subtitleFor, emptyText }) {
  const today = todayISO();
  const [selected, setSelected] = useState(today);

  const days = Array.from({ length: 7 }, (_, index) => {
    const iso = addDays(today, index);

    return { iso, count: bookings.filter((booking) => booking.booking_date === iso).length };
  });

  const sessions = bookings.filter((booking) => booking.booking_date === selected);

  return (
    <Card>
      <div className="mb-4 flex items-baseline justify-between">
        <h2 className="text-base font-semibold text-slate-900">Schedule</h2>
        <span className="text-sm text-slate-500">{monthYear(today)}</span>
      </div>

      <WeekStrip days={days} selected={selected} onSelect={setSelected} />

      <p className="mt-5 mb-2 text-sm font-medium text-slate-600">{formatDate(selected)}</p>

      {sessions.length === 0 ? (
        <p className="rounded-2xl bg-violet-50/60 p-4 text-sm text-slate-500">{emptyText}</p>
      ) : (
        <ul className="space-y-2">
          {sessions.map((booking) => (
            <SessionItem
              key={booking.id}
              booking={booking}
              title={titleFor(booking)}
              subtitle={subtitleFor ? subtitleFor(booking) : null}
            />
          ))}
        </ul>
      )}
    </Card>
  );
}
