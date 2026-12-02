import { useMemo, useState } from "react";

import AdminBookingModal from "../components/bookings/AdminBookingModal";
import BookingActions from "../components/bookings/BookingActions";
import BookingsTable from "../components/bookings/BookingsTable";
import PageHeader from "../components/layout/PageHeader";
import Button from "../components/ui/Button";
import Input from "../components/ui/Input";
import QueryState from "../components/ui/QueryState";
import Select from "../components/ui/Select";
import { useBookings } from "../hooks/useBookings";
import { useClasses } from "../hooks/useClasses";
import { useUsers } from "../hooks/useUsers";
import { ROLES, STATUS_LABELS } from "../utils/constants";

export default function AdminBookingsPage() {
  const [status, setStatus] = useState("");
  const [classId, setClassId] = useState("");
  const [date, setDate] = useState("");
  const [creating, setCreating] = useState(false);

  const { bookings, loading, error, reload } = useBookings({
    status: status || undefined,
    fitness_class_id: classId ? Number(classId) : undefined,
    booking_date: date || undefined
  });

  const { classes } = useClasses();
  const { users, byId: usersById } = useUsers();

  const classesById = useMemo(
    () => Object.fromEntries(classes.map((item) => [item.id, item])),
    [classes]
  );

  const students = users.filter((user) => user.role === ROLES.STUDENT);
  const hasFilters = Boolean(status || classId || date);

  return (
    <>
      <PageHeader
        title="Bookings"
        description="Review requests and manage every booking."
        actions={<Button onClick={() => setCreating(true)}>New booking</Button>}
      />

      <div className="mb-4 grid gap-3 sm:grid-cols-4">
        <Select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          {Object.entries(STATUS_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </Select>

        <Select aria-label="Filter by class" value={classId} onChange={(e) => setClassId(e.target.value)}>
          <option value="">All classes</option>
          {classes.map((fitnessClass) => (
            <option key={fitnessClass.id} value={fitnessClass.id}>
              {fitnessClass.title}
            </option>
          ))}
        </Select>

        <Input
          aria-label="Filter by date"
          type="date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />

        {hasFilters && (
          <Button
            variant="ghost"
            onClick={() => {
              setStatus("");
              setClassId("");
              setDate("");
            }}
          >
            Clear filters
          </Button>
        )}
      </div>

      <QueryState
        loading={loading}
        error={error}
        onRetry={reload}
        isEmpty={bookings.length === 0}
        emptyMessage={hasFilters ? "No bookings match these filters." : "No bookings yet."}
      >
        <BookingsTable
          bookings={bookings}
          classesById={classesById}
          usersById={usersById}
          showStudent
          renderActions={(booking) => <BookingActions booking={booking} onChanged={reload} />}
        />
      </QueryState>

      {creating && (
        <AdminBookingModal
          students={students}
          classes={classes}
          onClose={() => setCreating(false)}
          onSaved={() => {
            setCreating(false);
            reload();
          }}
        />
      )}
    </>
  );
}
