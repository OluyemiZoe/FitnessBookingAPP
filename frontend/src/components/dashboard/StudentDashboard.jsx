import { useMemo } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { useBookings } from "../../hooks/useBookings";
import { useClasses } from "../../hooks/useClasses";
import { useMemberships } from "../../hooks/useMemberships";
import MembershipCard from "../plans/MembershipCard";
import { ACTIVE_STATUSES, BOOKING_STATUS, MONTHLY_GOAL } from "../../utils/constants";
import { formatDate, todayISO } from "../../utils/format";
import Card from "../ui/Card";
import QueryState from "../ui/QueryState";
import DashboardHero from "./DashboardHero";
import ProgressRing from "./ProgressRing";
import ScheduleCard from "./ScheduleCard";
import StatCard from "./StatCard";
import UpcomingCard from "./UpcomingCard";

export default function StudentDashboard() {
  const { user } = useAuth();
  const { bookings, loading, error, reload } = useBookings();
  const { classes } = useClasses();
  const { current: currentPlan } = useMemberships();

  const classesById = useMemo(
    () => Object.fromEntries(classes.map((item) => [item.id, item])),
    [classes]
  );

  const today = todayISO();

  const upcoming = bookings
    .filter((b) => ACTIVE_STATUSES.includes(b.status) && b.booking_date >= today)
    .sort((a, b) => a.booking_date.localeCompare(b.booking_date) || a.id - b.id);

  const pending = upcoming.filter((b) => b.status === BOOKING_STATUS.PENDING).length;
  const accepted = upcoming.filter((b) => b.status === BOOKING_STATUS.ACCEPTED).length;

  const monthPrefix = today.slice(0, 7);
  const doneThisMonth = bookings.filter(
    (b) => b.status === BOOKING_STATUS.ACCEPTED && b.booking_date.startsWith(monthPrefix)
  ).length;

  const titleFor = (booking) => classesById[booking.fitness_class_id]?.title ?? "Class";

  const next = upcoming[0];

  const message = next
    ? `Your next session is ${titleFor(next)} on ${formatDate(next.booking_date)}.`
    : "You have nothing booked yet. Pick a class and reserve your seat.";

  return (
    <div className="space-y-6">
      <DashboardHero
        name={user.name}
        message={message}
        action={{ to: "/classes", label: "Book a class" }}
      />

      <QueryState loading={loading} error={error} onRetry={reload}>
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-2">
            <ScheduleCard
              bookings={upcoming}
              titleFor={titleFor}
              emptyText="Nothing booked for this day."
            />

            <UpcomingCard
              title="Coming up"
              bookings={upcoming}
              titleFor={titleFor}
              emptyText="No upcoming sessions."
              link={{ to: "/my-bookings", label: "All bookings" }}
            />
          </div>

          <div className="space-y-6">
            <MembershipCard membership={currentPlan} />

            <Card className="flex flex-col items-center text-center">
              <h2 className="mb-4 self-start text-base font-semibold text-slate-900">Monthly goal</h2>
              <ProgressRing
                value={doneThisMonth / MONTHLY_GOAL}
                label={`${doneThisMonth}/${MONTHLY_GOAL}`}
                caption="sessions"
              />
              <p className="mt-4 text-xs text-slate-500">
                Counts accepted bookings this month.{" "}
                <Link to="/classes" className="font-medium text-violet-600 hover:underline">
                  Find a class
                </Link>
              </p>
            </Card>

            <div className="grid grid-cols-2 gap-4 lg:grid-cols-1 xl:grid-cols-2">
              <StatCard icon="clock" label="Pending" value={pending} hint="Waiting for approval" tone="gradient" />
              <StatCard icon="check" label="Confirmed" value={accepted} hint="Upcoming and accepted" />
            </div>
          </div>
        </div>
      </QueryState>
    </div>
  );
}
