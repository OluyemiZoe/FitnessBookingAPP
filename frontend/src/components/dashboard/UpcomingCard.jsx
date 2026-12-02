import { Link } from "react-router-dom";

import Card from "../ui/Card";
import SessionItem from "./SessionItem";

/** The next few sessions, soonest first. */
export default function UpcomingCard({ title = "Coming up", bookings, titleFor, subtitleFor, emptyText, link }) {
  const next = bookings.slice(0, 5);

  return (
    <Card>
      <div className="mb-3 flex items-baseline justify-between">
        <h2 className="text-base font-semibold text-slate-900">{title}</h2>
        {link && (
          <Link to={link.to} className="text-sm font-medium text-violet-600 hover:underline">
            {link.label}
          </Link>
        )}
      </div>

      {next.length === 0 ? (
        <p className="rounded-2xl bg-violet-50/60 p-4 text-sm text-slate-500">{emptyText}</p>
      ) : (
        <ul className="space-y-2">
          {next.map((booking) => (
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
