import { useState } from "react";

import CancelSessionModal from "../components/classes/CancelSessionModal";
import ClassFormModal from "../components/classes/ClassFormModal";
import PageHeader from "../components/layout/PageHeader";
import Button from "../components/ui/Button";
import ConfirmDialog from "../components/ui/ConfirmDialog";
import QueryState from "../components/ui/QueryState";
import { Table, Td } from "../components/ui/Table";
import { useAction } from "../hooks/useAction";
import { useClasses } from "../hooks/useClasses";
import { useInstructors } from "../hooks/useInstructors";
import { classService } from "../services/classService";
import { formatDays, formatTimeRange } from "../utils/format";

export default function AdminClassesPage() {
  const { classes, loading, error, reload } = useClasses();
  const { instructors, byId: instructorsById } = useInstructors();

  // null = closed, {} = creating, {fitnessClass} = editing
  const [form, setForm] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [cancelling, setCancelling] = useState(null);

  const { run: remove, pending } = useAction((id) => classService.remove(id), {
    successMessage: "Class deleted"
  });

  async function handleDelete() {
    const result = await remove(deleting.id);

    if (result.ok) {
      setDeleting(null);
      reload();
    }
  }

  return (
    <>
      <PageHeader
        title="Manage classes"
        description="Create classes, set their capacity and assign instructors."
        actions={<Button onClick={() => setForm({})}>New class</Button>}
      />

      <QueryState
        loading={loading}
        error={error}
        onRetry={reload}
        isEmpty={classes.length === 0}
        emptyMessage="No classes yet. Create the first one."
      >
        <Table headers={["Class", "Days", "Time", "Instructor", "Capacity", ""]}>
          {classes.map((fitnessClass) => (
            <tr key={fitnessClass.id}>
              <Td className="font-medium text-slate-900">{fitnessClass.title}</Td>
              <Td>{formatDays(fitnessClass.days_of_week)}</Td>
              <Td>
                {formatTimeRange(fitnessClass.start_time, fitnessClass.end_time) || (
                  <span className="text-slate-400">All day</span>
                )}
              </Td>
              <Td>
                {instructorsById[fitnessClass.instructor_id]?.name ?? (
                  <span className="text-slate-400">Unassigned</span>
                )}
              </Td>
              <Td>{fitnessClass.capacity}</Td>
              <Td className="text-right">
                <div className="flex justify-end gap-2">
                  <Button size="sm" variant="secondary" onClick={() => setForm({ fitnessClass })}>
                    Edit
                  </Button>
                  <Button size="sm" variant="secondary" onClick={() => setCancelling(fitnessClass)}>
                    Cancel a session
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setDeleting(fitnessClass)}>
                    Delete
                  </Button>
                </div>
              </Td>
            </tr>
          ))}
        </Table>
      </QueryState>

      {form && (
        <ClassFormModal
          fitnessClass={form.fitnessClass}
          instructors={instructors}
          onClose={() => setForm(null)}
          onSaved={() => {
            setForm(null);
            reload();
          }}
        />
      )}

      {cancelling && (
        <CancelSessionModal
          fitnessClass={cancelling}
          onClose={() => setCancelling(null)}
          onDone={() => setCancelling(null)}
        />
      )}

      <ConfirmDialog
        open={Boolean(deleting)}
        title={`Delete ${deleting?.title}?`}
        message="A class that still has pending or accepted bookings cannot be deleted. Decline or cancel those first."
        confirmLabel="Delete class"
        danger
        loading={pending}
        onConfirm={handleDelete}
        onCancel={() => setDeleting(null)}
      />
    </>
  );
}
