import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { bookingService } from "../../services/bookingService";
import { todayISO } from "../../utils/format";
import Alert from "../ui/Alert";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";

export default function RescheduleModal({ booking, onClose, onSaved }) {
  const [date, setDate] = useState(booking.booking_date);

  const { run, pending } = useAction(
    () => bookingService.reschedule(booking.id, { booking_date: date }),
    { successMessage: "Booking moved" }
  );

  async function handleSave() {
    const result = await run();

    if (result.ok) onSaved();
  }

  return (
    <Modal
      open
      title="Change date"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button
            onClick={handleSave}
            loading={pending}
            disabled={!date || date === booking.booking_date}
          >
            Move booking
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Input
          label="New date"
          type="date"
          min={todayISO()}
          value={date}
          onChange={(event) => setDate(event.target.value)}
        />
        <Alert>A moved booking goes back to "pending" until it is approved again.</Alert>
      </div>
    </Modal>
  );
}
