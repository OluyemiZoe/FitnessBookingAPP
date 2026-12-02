import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { bookingService } from "../../services/bookingService";
import { todayISO } from "../../utils/format";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";
import Select from "../ui/Select";

/** An admin books a class on behalf of a student. */
export default function AdminBookingModal({ students, classes, onClose, onSaved }) {
  const [studentId, setStudentId] = useState("");
  const [classId, setClassId] = useState("");
  const [date, setDate] = useState(todayISO());

  const { run, pending } = useAction(
    () =>
      bookingService.create({
        student_id: Number(studentId),
        fitness_class_id: Number(classId),
        booking_date: date
      }),
    { successMessage: "Booking created" }
  );

  async function handleSave() {
    const result = await run();

    if (result.ok) onSaved();
  }

  return (
    <Modal
      open
      title="New booking"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button
            onClick={handleSave}
            loading={pending}
            disabled={!studentId || !classId || !date}
          >
            Create booking
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Select label="Student" value={studentId} onChange={(e) => setStudentId(e.target.value)}>
          <option value="">Choose a student…</option>
          {students.map((student) => (
            <option key={student.id} value={student.id}>
              {student.name} ({student.email})
            </option>
          ))}
        </Select>

        <Select label="Class" value={classId} onChange={(e) => setClassId(e.target.value)}>
          <option value="">Choose a class…</option>
          {classes.map((fitnessClass) => (
            <option key={fitnessClass.id} value={fitnessClass.id}>
              {fitnessClass.title}
            </option>
          ))}
        </Select>

        <Input
          label="Date"
          type="date"
          min={todayISO()}
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
      </div>
    </Modal>
  );
}
