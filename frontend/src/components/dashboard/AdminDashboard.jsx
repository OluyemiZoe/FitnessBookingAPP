import { useMemo } from "react";

import { useAuth } from "../../hooks/useAuth";
import { useBookings } from "../../hooks/useBookings";
import { useClasses } from "../../hooks/useClasses";
import { useUsers } from "../../hooks/useUsers";
import { ACTIVE_STATUSES, BOOKING_STATUS, ROLES } from "../../utils/constants";
import { todayISO } from "../../utils/format";
import BookingActions from "../bookings/BookingActions";
import BookingsTable from "../bookings/BookingsTable";
import Card from "../ui/Card";
import QueryState from "../ui/QueryState";
import DashboardHero from "./DashboardHero";
import ProgressRing from "./ProgressRing";
import ScheduleCard from "./ScheduleCard";
import StatCard from "./StatCard";

export default function AdminDashboard() {
  const { user } = useAuth();

  const { bookings, loading, error, reload } = useBookings();
  const { classes } = useClasses();
  const { users, byId: usersById } = useUsers();

  const classesById = useMemo(
    () => Object.fromEntries(classes.map((item) => [item.id, item])),
    [classes]
  );

  const today = todayISO();

  const active = bookings.filter((b) => ACTIVE_STATUSES.includes(b.status) && b.booking_date >= today);
  const pending = bookings.filter((b) => b.status === BOOKING_STATUS.PENDING);
  const todays = active.filter((b) => b.booking_date === today).length;
  const students = users.filter((u) => u.role === ROLES.STUDENT).length;

  const accepted = bookings.filter((b) => b.status === BOOKING_STATUS.ACCEPTED).length;
  const declined = bookings.filter((b) => b.status === BOOKING_STATUS.DECLINED).length;
  const reviewed = accepted + declined;
  const approval = reviewed ? accepted / reviewed : 0;

  const titleFor = (booking) => classesById[booking.fitness_class_id]?.title ?? "Class";
  const subtitleFor = (booking) => usersById[booking.student_id]?.name ?? `Student #${booking.student_id}`;

  const message =
    pending.length > 0
      ? `${pending.length} booking ${pending.length === 1 ? "request is" : "requests are"} waiting for your review.`
      : "All caught up. There are no booking requests waiting.";

  return (
    <div className="space-y-6">
      <DashboardHero
        name={user.name}
        message={message}
        action={{ to: "/admin/bookings", label: "Review bookings" }}
      />

      <QueryState loading={loading} error={error} onRetry={reload}>
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <StatCard icon="clock" label="Pending requests" value={pending.length} tone="gradient" />
          <StatCard icon="calendar" label="Today" value={todays} hint="Active bookings today" />
          <StatCard icon="dumbbell" label="Classes" value={classes.length} />
          <StatCard icon="users" label="Students" value={students} />
        </div>

        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-2">
            <ScheduleCard
              bookings={active}
              titleFor={titleFor}
              subtitleFor={subtitleFor}
              emptyText="No bookings for this day."
            />

            <Card>
              <h2 className="mb-3 text-base font-semibold text-slate-900">Needs review</h2>

              {pending.length === 0 ? (
                <p className="rounded-2xl bg-violet-50/60 p-4 text-sm text-slate-500">
                  Nothing is waiting for approval.
                </p>
              ) : (
                <BookingsTable
                  bookings={pending.slice(0, 5)}
                  classesById={classesById}
                  usersById={usersById}
                  showStudent
                  renderActions={(booking) => <BookingActions booking={booking} onChanged={reload} />}
                />
              )}
            </Card>
          </div>

          <Card className="flex h-fit flex-col items-center text-center">
            <h2 className="mb-4 self-start text-base font-semibold text-slate-900">Approval rate</h2>
            <ProgressRing
              value={approval}
              label={`${Math.round(approval * 100)}%`}
              caption={`${accepted} of ${reviewed} reviewed`}
            />
            <p className="mt-4 text-xs text-slate-500">Accepted bookings out of accepted and declined.</p>
          </Card>
        </div>
      </QueryState>
    </div>
  );
}
