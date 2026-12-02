import { useMemo } from "react";

import { useAsyncData } from "../../hooks/useAsyncData";
import { useAuth } from "../../hooks/useAuth";
import { useBookings } from "../../hooks/useBookings";
import { classService } from "../../services/classService";
import { ACTIVE_STATUSES, BOOKING_STATUS } from "../../utils/constants";
import { todayISO } from "../../utils/format";
import Card from "../ui/Card";
import QueryState from "../ui/QueryState";
import DashboardHero from "./DashboardHero";
import ProgressRing from "./ProgressRing";
import ScheduleCard from "./ScheduleCard";
import StatCard from "./StatCard";
import UpcomingCard from "./UpcomingCard";

export default function InstructorDashboard() {
  const { user } = useAuth();

  const myClasses = useAsyncData(() => classService.byInstructor(user.id), [user.id]);
  const { bookings, loading, error, reload } = useBookings();

  const classes = myClasses.data || [];

  const classesById = useMemo(
    () => Object.fromEntries(classes.map((item) => [item.id, item])),
    [classes]
  );

  const today = todayISO();

  const upcoming = bookings
    .filter((b) => ACTIVE_STATUSES.includes(b.status) && b.booking_date >= today)
    .sort((a, b) => a.booking_date.localeCompare(b.booking_date) || a.id - b.id);

  const confirmed = upcoming.filter((b) => b.status === BOOKING_STATUS.ACCEPTED).length;
  const students = new Set(upcoming.map((b) => b.student_id)).size;

  const titleFor = (booking) => classesById[booking.fitness_class_id]?.title ?? "Class";
  const subtitleFor = (booking) => `Student #${booking.student_id}`;

  const message =
    classes.length === 0
      ? "You have no classes assigned yet. An admin can assign you to one."
      : `You teach ${classes.length} ${classes.length === 1 ? "class" : "classes"}. Here is what is coming up.`;

  return (
    <div className="space-y-6">
      <DashboardHero
        name={user.name}
        message={message}
        action={{ to: "/teaching", label: "View my classes" }}
      />

      <QueryState
        loading={loading || myClasses.loading}
        error={error || myClasses.error}
        onRetry={() => {
          reload();
          myClasses.reload();
        }}
      >
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-2">
            <ScheduleCard
              bookings={upcoming}
              titleFor={titleFor}
              subtitleFor={subtitleFor}
              emptyText="No sessions booked for this day."
            />

            <UpcomingCard
              title="Next sessions"
              bookings={upcoming}
              titleFor={titleFor}
              subtitleFor={subtitleFor}
              emptyText="Nobody has booked your classes yet."
              link={{ to: "/teaching", label: "Roster" }}
            />
          </div>

          <div className="space-y-6">
            <Card className="flex flex-col items-center text-center">
              <h2 className="mb-4 self-start text-base font-semibold text-slate-900">Confirmed</h2>
              <ProgressRing
                value={upcoming.length ? confirmed / upcoming.length : 0}
                label={`${confirmed}/${upcoming.length}`}
                caption="upcoming bookings"
              />
              <p className="mt-4 text-xs text-slate-500">Accepted out of all upcoming bookings.</p>
            </Card>

            <div className="grid grid-cols-2 gap-4 lg:grid-cols-1 xl:grid-cols-2">
              <StatCard icon="dumbbell" label="My classes" value={classes.length} tone="gradient" />
              <StatCard icon="users" label="Students" value={students} hint="With upcoming bookings" />
            </div>
          </div>
        </div>
      </QueryState>
    </div>
  );
}
