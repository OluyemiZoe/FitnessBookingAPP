import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { classService } from "../../services/classService";
import { formatDays, todayISO } from "../../utils/format";
import Alert from "../ui/Alert";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";

/** Admin: cancel a single session of a class (holiday, instructor ill...). */
export default function CancelSessionModal({ fitnessClass, onClose, onDone }) {
  const [date, setDate] = useState("");
  const [reason, setReason] = useState("");

  const { run, pending } = useAction(
    () => classService.cancelSession(fitnessClass.id, date, reason.trim()),
    { successMessage: "Session cancelled. Members have been notified." }
  );

  async function handleCancel() {
    const result = await run();

    if (result.ok) onDone();
  }

  return (
    <Modal
      open
      title={`Cancel a ${fitnessClass.title} session`}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Keep it
          </Button>
          <Button variant="danger" onClick={handleCancel} loading={pending} disabled={!date}>
            Cancel this session
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Alert tone="error">
          Everyone booked into that day is cancelled, gets their class credit back and an email.
        </Alert>

        <Input
          label="Date of the session"
          type="date"
          min={todayISO()}
          value={date}
          onChange={(event) => setDate(event.target.value)}
          hint={`This class runs: ${formatDays(fitnessClass.days_of_week)}`}
        />

        <Input
          label="Reason (optional, included in the email)"
          value={reason}
          maxLength={200}
          onChange={(event) => setReason(event.target.value)}
        />
      </div>
    </Modal>
  );
}
