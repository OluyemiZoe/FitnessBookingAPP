import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { fitnessService } from "../../services/fitnessService";
import { todayISO } from "../../utils/format";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";

const FIELDS = [
  { name: "steps", label: "Steps", max: 200000 },
  { name: "calories", label: "Calories burned", max: 20000 },
  { name: "active_minutes", label: "Active minutes", max: 1440 },
  { name: "distance_km", label: "Distance (km)", max: 500, step: "0.1" },
  { name: "avg_heart_rate", label: "Avg heart rate (bpm)", max: 250 },
  { name: "sleep_minutes", label: "Sleep (minutes)", max: 1440 }
];

/** Log a day by hand (for when no device is connected). */
export default function LogActivityModal({ onClose, onSaved }) {
  const [date, setDate] = useState(todayISO());
  const [values, setValues] = useState({});

  const { run, pending } = useAction(
    (day, payload) => fitnessService.logActivity(day, payload),
    { successMessage: "Activity saved" }
  );

  async function handleSubmit(event) {
    event.preventDefault();

    // Send only the fields that were filled in.
    const payload = {};

    FIELDS.forEach(({ name }) => {
      if (values[name] !== undefined && values[name] !== "") {
        payload[name] = Number(values[name]);
      }
    });

    const result = await run(date, payload);

    if (result.ok) onSaved();
  }

  return (
    <Modal open title="Log activity" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input label="Date" type="date" max={todayISO()} value={date} onChange={(e) => setDate(e.target.value)} required />

        <div className="grid grid-cols-2 gap-4">
          {FIELDS.map(({ name, label, max, step }) => (
            <Input
              key={name}
              label={label}
              name={name}
              type="number"
              min="0"
              max={max}
              step={step || "1"}
              value={values[name] ?? ""}
              onChange={(e) => setValues((current) => ({ ...current, [name]: e.target.value }))}
            />
          ))}
        </div>

        <p className="text-xs text-slate-500">Leave a box empty to keep its saved value for that day.</p>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={pending}>
            Save
          </Button>
        </div>
      </form>
    </Modal>
  );
}
