import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

import BookingActions from "../components/bookings/BookingActions";
import BookingsTable from "../components/bookings/BookingsTable";
import PageHeader from "../components/layout/PageHeader";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import QueryState from "../components/ui/QueryState";
import Select from "../components/ui/Select";
import { useBookings } from "../hooks/useBookings";
import { useAction } from "../hooks/useAction";
import { useClasses } from "../hooks/useClasses";
import { useWaitlist } from "../hooks/useWaitlist";
import { waitlistService } from "../services/waitlistService";
import { STATUS_LABELS } from "../utils/constants";
import { formatDate } from "../utils/format";

export default function MyBookingsPage() {
  const [status, setStatus] = useState("");

  const { bookings, loading, error, reload } = useBookings({ status: status || undefined });
  const { classes } = useClasses();
  const waitlist = useWaitlist();

  const { run: leaveWaitlist, pending: leaving } = useAction(
    (id) => waitlistService.leave(id),
    { successMessage: "You left the waitlist" }
  );

  async function handleLeave(id) {
    const result = await leaveWaitlist(id);

    if (result.ok) waitlist.reload();
  }

  const classesById = useMemo(
    () => Object.fromEntries(classes.map((item) => [item.id, item])),
    [classes]
  );

  return (
    <>
      <PageHeader
        title="My bookings"
        description="New and moved bookings wait for an admin to accept them."
        actions={
          <Select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {Object.entries(STATUS_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </Select>
        }
      />

      <QueryState
        loading={loading}
        error={error}
        onRetry={reload}
        isEmpty={bookings.length === 0}
        emptyMessage={
          <>
            You have no bookings yet.{" "}
            <Link to="/classes" className="font-medium text-violet-600 hover:underline">
              Browse classes
            </Link>
          </>
        }
      >
        <BookingsTable
          bookings={bookings}
          classesById={classesById}
          renderActions={(booking) => <BookingActions booking={booking} onChanged={reload} />}
        />
      </QueryState>

      {waitlist.entries.length > 0 && (
        <section className="mt-8">
          <h2 className="mb-3 text-base font-semibold text-slate-900">Waitlist</h2>

          <div className="space-y-2">
            {waitlist.entries.map((entry) => (
              <Card key={entry.id} className="flex items-center justify-between gap-4 !p-4">
                <div>
                  <p className="font-medium text-slate-900">
                    {classesById[entry.fitness_class_id]?.title ?? `Class #${entry.fitness_class_id}`}
                  </p>
                  <p className="text-sm text-slate-500">
                    {formatDate(entry.booking_date)} · you are number {entry.position} in line
                  </p>
                </div>

                <Button size="sm" variant="secondary" loading={leaving} onClick={() => handleLeave(entry.id)}>
                  Leave
                </Button>
              </Card>
            ))}
          </div>
        </section>
      )}
    </>
  );
}
