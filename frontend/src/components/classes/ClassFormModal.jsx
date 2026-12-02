import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { classService } from "../../services/classService";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";
import Select from "../ui/Select";
import WeekdayPicker from "./WeekdayPicker";

/** Admin form to create a class, or edit one when `fitnessClass` is given. */
export default function ClassFormModal({ fitnessClass, instructors, onClose, onSaved }) {
  const editing = Boolean(fitnessClass);

  const [title, setTitle] = useState(fitnessClass?.title ?? "");
  const [capacity, setCapacity] = useState(String(fitnessClass?.capacity ?? 10));
  const [instructorId, setInstructorId] = useState(
    fitnessClass?.instructor_id ? String(fitnessClass.instructor_id) : ""
  );
  const [startTime, setStartTime] = useState(fitnessClass?.start_time?.slice(0, 5) ?? "");
  const [endTime, setEndTime] = useState(fitnessClass?.end_time?.slice(0, 5) ?? "");
  const [days, setDays] = useState(fitnessClass?.days_of_week ?? []);
  const [errors, setErrors] = useState({});

  const { run, pending } = useAction(
    (payload) =>
      editing
        ? classService.update(fitnessClass.id, payload)
        : classService.create(payload),
    { successMessage: editing ? "Class updated" : "Class created" }
  );

  async function handleSubmit(event) {
    event.preventDefault();

    const found = {};
    const seats = Number(capacity);

    if (!title.trim()) found.title = "Enter a title";
    if (!Number.isInteger(seats) || seats < 1 || seats > 1000) {
      found.capacity = "Capacity must be a whole number from 1 to 1000";
    }

    if (startTime && endTime && endTime <= startTime) {
      found.endTime = "End time must be after the start time";
    }

    setErrors(found);

    if (Object.keys(found).length > 0) return;

    const result = await run({
      title: title.trim(),
      capacity: seats,
      instructor_id: instructorId ? Number(instructorId) : null,
      start_time: startTime || null,
      end_time: endTime || null,
      days_of_week: days.length > 0 ? days : null
    });

    if (result.ok) onSaved();
  }

  return (
    <Modal open title={editing ? "Edit class" : "New class"} onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <Input
          label="Title"
          name="title"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          error={errors.title}
        />

        <Input
          label="Capacity (seats per date)"
          name="capacity"
          type="number"
          min="1"
          value={capacity}
          onChange={(event) => setCapacity(event.target.value)}
          error={errors.capacity}
        />

        <div className="grid grid-cols-2 gap-4">
          <Input
            label="Starts"
            name="start"
            type="time"
            value={startTime}
            onChange={(event) => setStartTime(event.target.value)}
          />
          <Input
            label="Ends"
            name="end"
            type="time"
            value={endTime}
            onChange={(event) => setEndTime(event.target.value)}
            error={errors.endTime}
          />
        </div>

        <WeekdayPicker value={days} onChange={setDays} />

        <Select
          label="Instructor"
          name="instructor"
          value={instructorId}
          onChange={(event) => setInstructorId(event.target.value)}
        >
          <option value="">Unassigned</option>
          {instructors.map((instructor) => (
            <option key={instructor.id} value={instructor.id}>
              {instructor.name}
            </option>
          ))}
        </Select>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={pending}>
            {editing ? "Save changes" : "Create class"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
