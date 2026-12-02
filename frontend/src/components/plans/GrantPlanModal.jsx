import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { paymentService } from "../../services/paymentService";
import Alert from "../ui/Alert";
import Button from "../ui/Button";
import Modal from "../ui/Modal";
import Select from "../ui/Select";

/** Admin: activate a plan for a member who paid in cash, by transfer or POS. */
export default function GrantPlanModal({ students, plans, onClose, onSaved }) {
  const [studentId, setStudentId] = useState("");
  const [planId, setPlanId] = useState("");

  const { run, pending } = useAction(
    () => paymentService.grantPlan(Number(studentId), Number(planId)),
    { successMessage: "Plan activated" }
  );

  async function handleSave() {
    const result = await run();

    if (result.ok) onSaved();
  }

  return (
    <Modal
      open
      title="Activate a plan"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={handleSave} loading={pending} disabled={!studentId || !planId}>
            Activate plan
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Alert>Use this when a member paid at the gym. The plan starts today and the payment is recorded.</Alert>

        <Select label="Member" value={studentId} onChange={(e) => setStudentId(e.target.value)}>
          <option value="">Choose a member…</option>
          {students.map((student) => (
            <option key={student.id} value={student.id}>
              {student.name} ({student.email})
            </option>
          ))}
        </Select>

        <Select label="Plan" value={planId} onChange={(e) => setPlanId(e.target.value)}>
          <option value="">Choose a plan…</option>
          {plans.map((plan) => (
            <option key={plan.id} value={plan.id}>
              {plan.name}
            </option>
          ))}
        </Select>
      </div>
    </Modal>
  );
}
