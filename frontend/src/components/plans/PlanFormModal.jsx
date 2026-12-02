import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { planService } from "../../services/planService";
import { PLAN_KINDS } from "../../utils/constants";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";
import Select from "../ui/Select";

/** Admin form to create a plan, or edit one when `plan` is given. */
export default function PlanFormModal({ plan, onClose, onSaved }) {
  const editing = Boolean(plan);

  const [form, setForm] = useState({
    name: plan?.name ?? "",
    description: plan?.description ?? "",
    kind: plan?.kind ?? "monthly",
    price: plan ? String(plan.price_kobo / 100) : "",
    classes: plan?.classes_included ? String(plan.classes_included) : "",
    days: plan ? String(plan.duration_days) : "30",
    active: plan?.is_active ?? true
  });
  const [errors, setErrors] = useState({});

  const { run, pending } = useAction(
    (payload) => (editing ? planService.update(plan.id, payload) : planService.create(payload)),
    { successMessage: editing ? "Plan updated" : "Plan created" }
  );

  function update(field) {
    return (event) => setForm((current) => ({ ...current, [field]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    const found = {};
    const price = Number(form.price);
    const days = Number(form.days);
    const classes = form.classes === "" ? null : Number(form.classes);

    if (!form.name.trim()) found.name = "Give the plan a name";
    if (!(price > 0)) found.price = "Enter a price greater than zero";
    if (!Number.isInteger(days) || days < 1 || days > 730) found.days = "Between 1 and 730 days";
    if (classes !== null && (!Number.isInteger(classes) || classes < 1)) {
      found.classes = "A whole number of classes, or leave empty for unlimited";
    }
    if (form.kind === "pack" && classes === null) found.classes = "A class pack needs a number of classes";

    setErrors(found);

    if (Object.keys(found).length > 0) return;

    const result = await run({
      name: form.name.trim(),
      description: form.description.trim() || null,
      kind: form.kind,
      price_kobo: Math.round(price * 100),
      classes_included: classes,
      duration_days: days,
      is_active: form.active
    });

    if (result.ok) onSaved();
  }

  return (
    <Modal open title={editing ? "Edit plan" : "New plan"} onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <Input label="Name" name="name" value={form.name} onChange={update("name")} error={errors.name} />

        <Input
          label="Description (optional)"
          name="description"
          value={form.description}
          onChange={update("description")}
        />

        <Select label="Type" value={form.kind} onChange={update("kind")}>
          {Object.entries(PLAN_KINDS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </Select>

        <div className="grid grid-cols-2 gap-4">
          <Input
            label="Price (naira)"
            name="price"
            type="number"
            min="0"
            step="0.01"
            value={form.price}
            onChange={update("price")}
            error={errors.price}
          />
          <Input
            label="Valid for (days)"
            name="days"
            type="number"
            min="1"
            value={form.days}
            onChange={update("days")}
            error={errors.days}
          />
        </div>

        <Input
          label="Number of classes"
          name="classes"
          type="number"
          min="1"
          placeholder="Empty = unlimited"
          value={form.classes}
          onChange={update("classes")}
          error={errors.classes}
        />

        <label className="flex items-center gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={form.active}
            onChange={(event) => setForm((current) => ({ ...current, active: event.target.checked }))}
            className="h-4 w-4 rounded border-slate-300 accent-violet-600"
          />
          Available to buy
        </label>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={pending}>
            {editing ? "Save changes" : "Create plan"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
