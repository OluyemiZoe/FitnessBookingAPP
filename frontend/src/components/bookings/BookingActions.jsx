import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { useAuth } from "../../hooks/useAuth";
import { usePolicy } from "../../hooks/usePolicy";
import { useToast } from "../../hooks/useToast";
import { bookingService } from "../../services/bookingService";
import { ACTIVE_STATUSES, BOOKING_STATUS, ROLES } from "../../utils/constants";
import Button from "../ui/Button";
import ConfirmDialog from "../ui/ConfirmDialog";
import RescheduleModal from "./RescheduleModal";

const CONFIRMS = {
  cancel: {
    title: "Cancel this booking?",
    message: "Your seat will be released for other students.",
    label: "Cancel booking",
    success: "Booking cancelled"
  },
  decline: {
    title: "Decline this booking?",
    message: "The student's seat will be released.",
    label: "Decline",
    success: "Booking declined"
  },
  remove: {
    title: "Delete this booking?",
    message: "The record is removed permanently.",
    label: "Delete",
    success: "Booking deleted"
  }
};

const CALLS = {
  accept: bookingService.accept,
  cancel: bookingService.cancel,
  decline: bookingService.decline,
  remove: bookingService.remove
};

/**
 * The buttons that make sense for one booking, depending on who is logged in
 * (students manage their own bookings, admins review them) and its status.
 */
export default function BookingActions({ booking, onChanged }) {
  const { user } = useAuth();
  const toast = useToast();
  const { policy } = usePolicy();

  const [confirming, setConfirming] = useState(null);
  const [rescheduling, setRescheduling] = useState(false);

  const { run: runConfirmed, pending } = useAction((type) => CALLS[type](booking.id));
  const { run: runAccept, pending: accepting } = useAction(CALLS.accept, {
    successMessage: "Booking accepted"
  });

  const active = ACTIVE_STATUSES.includes(booking.status);
  const isAdmin = user.role === ROLES.ADMIN;
  const isStudent = user.role === ROLES.STUDENT;

  async function handleConfirm() {
    const result = await runConfirmed(confirming);

    if (result.ok) {
      toast.success(CONFIRMS[confirming].success);
      setConfirming(null);
      onChanged();
    }
  }

  async function handleAccept() {
    const result = await runAccept(booking.id);

    if (result.ok) onChanged();
  }

  if (!isAdmin && !isStudent) return null;

  const config = confirming ? { ...CONFIRMS[confirming] } : null;

  // Tell students what cancelling means for their class credit.
  if (config && confirming === "cancel" && booking.credit_used) {
    config.message =
      `Cancel at least ${policy.cancel_hours} hours before the class to get your class credit back. ` +
      "Cancelling later uses the credit.";
  }

  return (
    <div className="flex flex-wrap justify-end gap-2">
      {isAdmin && booking.status === BOOKING_STATUS.PENDING && (
        <Button size="sm" onClick={handleAccept} loading={accepting}>
          Accept
        </Button>
      )}

      {isStudent && active && (
        <Button size="sm" variant="secondary" onClick={() => setRescheduling(true)}>
          Change date
        </Button>
      )}

      {isStudent && active && (
        <Button size="sm" variant="secondary" onClick={() => setConfirming("cancel")}>
          Cancel
        </Button>
      )}

      {isAdmin && active && (
        <Button size="sm" variant="secondary" onClick={() => setConfirming("decline")}>
          Decline
        </Button>
      )}

      {isAdmin && (
        <Button size="sm" variant="ghost" onClick={() => setConfirming("remove")}>
          Delete
        </Button>
      )}

      <ConfirmDialog
        open={Boolean(config)}
        title={config?.title}
        message={config?.message}
        confirmLabel={config?.label}
        danger
        loading={pending}
        onConfirm={handleConfirm}
        onCancel={() => setConfirming(null)}
      />

      {rescheduling && (
        <RescheduleModal
          booking={booking}
          onClose={() => setRescheduling(false)}
          onSaved={() => {
            setRescheduling(false);
            onChanged();
          }}
        />
      )}
    </div>
  );
}
