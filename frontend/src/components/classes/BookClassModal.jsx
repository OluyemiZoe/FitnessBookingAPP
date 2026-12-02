import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAction } from "../../hooks/useAction";
import { useToast } from "../../hooks/useToast";
import { bookingService } from "../../services/bookingService";
import { classService } from "../../services/classService";
import { waitlistService } from "../../services/waitlistService";
import { formatDate, formatDays, formatTimeRange, todayISO } from "../../utils/format";
import Alert from "../ui/Alert";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";
import Select from "../ui/Select";

/**
 * A student picks a class and a date, and books it. With a plan the booking is
 * instant; a full class offers the waitlist instead.
 * `initialClassId` pre-selects a class (when opened from a class card).
 */
export default function BookClassModal({
  classes,
  instructorsById = {},
  initialClassId = "",
  onClose,
  onBooked
}) {
  const toast = useToast();

  const [classId, setClassId] = useState(initialClassId ? String(initialClassId) : "");
  const [date, setDate] = useState(todayISO());
  const [availability, setAvailability] = useState(null);
  const [checking, setChecking] = useState(false);
  const [needsPlan, setNeedsPlan] = useState(false);

  const { run: book, pending: booking } = useAction(() =>
    bookingService.create({ fitness_class_id: Number(classId), booking_date: date })
  );

  const { run: joinWaitlist, pending: joining } = useAction(
    () => waitlistService.join(Number(classId), date),
    { successMessage: "You are on the waitlist. We will book you in if a seat opens." }
  );

  // Ask the API how many seats are left whenever the class or date changes.
  useEffect(() => {
    setNeedsPlan(false);

    if (!classId || !date) {
      setAvailability(null);
      return undefined;
    }

    let cancelled = false;

    setChecking(true);

    classService
      .availability(classId, date)
      .then((result) => {
        if (!cancelled) setAvailability(result);
      })
      .catch(() => {
        if (!cancelled) setAvailability(null);
      })
      .finally(() => {
        if (!cancelled) setChecking(false);
      });

    return () => {
      cancelled = true;
    };
  }, [classId, date]);

  async function handleBook() {
    const result = await book();

    if (result.ok) {
      toast.success(
        result.data.status === "accepted"
          ? "You are booked. See you there!"
          : "Booking requested. It will be confirmed by an admin."
      );
      onBooked(result.data);
    } else if (result.error.status === 402) {
      setNeedsPlan(true);
    }
  }

  async function handleWaitlist() {
    const result = await joinWaitlist();

    if (result.ok) {
      onBooked(result.data);
    } else if (result.error.status === 402) {
      setNeedsPlan(true);
    }
  }

  const chosen = classes.find((item) => String(item.id) === classId);
  const closedDay = availability !== null && availability.runs === false;
  const cancelledDay = availability !== null && availability.cancelled === true;
  const full =
    availability !== null && !closedDay && !cancelledDay && availability.available === 0;
  const canAct = Boolean(classId && date) && !closedDay && !cancelledDay;

  return (
    <Modal
      open
      title="Book a class"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>

          {full ? (
            <Button onClick={handleWaitlist} loading={joining} disabled={!canAct}>
              Join the waitlist
            </Button>
          ) : (
            <Button onClick={handleBook} loading={booking} disabled={!canAct}>
              Book now
            </Button>
          )}
        </>
      }
    >
      <div className="space-y-4">
        <Select label="Class" value={classId} onChange={(event) => setClassId(event.target.value)}>
          <option value="">Choose a class…</option>
          {classes.map((fitnessClass) => {
            const instructor = instructorsById[fitnessClass.instructor_id];

            return (
              <option key={fitnessClass.id} value={fitnessClass.id}>
                {fitnessClass.title}
                {instructor ? ` · ${instructor.name}` : ""}
              </option>
            );
          })}
        </Select>

        <Input
          label="Date"
          type="date"
          min={todayISO()}
          value={date}
          onChange={(event) => setDate(event.target.value)}
          hint={chosen ? `Runs: ${formatDays(chosen.days_of_week)}` : undefined}
        />

        {classId && date && (
          <p className="text-sm text-slate-600">
            {formatDate(date)}:{" "}
            {checking && "checking seats…"}
            {!checking && availability && !closedDay && !cancelledDay && (
              <strong className={full ? "text-red-600" : "text-emerald-700"}>
                {full
                  ? "fully booked"
                  : `${availability.available} of ${availability.capacity} seats left`}
              </strong>
            )}
            {chosen && formatTimeRange(chosen.start_time, chosen.end_time) && (
              <span className="text-slate-500"> · {formatTimeRange(chosen.start_time, chosen.end_time)}</span>
            )}
          </p>
        )}

        {closedDay && <Alert tone="error">This class does not run on that day. Pick another date.</Alert>}
        {cancelledDay && <Alert tone="error">This session has been cancelled. Pick another date.</Alert>}
        {full && <Alert>This class is full on that date. Join the waitlist and we will book you if a seat opens.</Alert>}

        {needsPlan && (
          <Alert tone="error">
            You need an active plan first.{" "}
            <Link to="/plans" className="font-semibold underline">
              Choose a plan
            </Link>
          </Alert>
        )}
      </div>
    </Modal>
  );
}
