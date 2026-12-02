import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { fitnessService } from "../../services/fitnessService";
import { formatDate } from "../../utils/format";
import Badge from "../ui/Badge";
import Button from "../ui/Button";
import ConfirmDialog from "../ui/ConfirmDialog";
import { Table, Td } from "../ui/Table";

/** The daily records, newest first. */
export default function ActivityHistory({ records, onChanged }) {
  const [removing, setRemoving] = useState(null);

  const { run, pending } = useAction((id) => fitnessService.removeActivity(id), {
    successMessage: "Record deleted"
  });

  async function handleRemove() {
    const result = await run(removing.id);

    if (result.ok) {
      setRemoving(null);
      onChanged();
    }
  }

  const newestFirst = [...records].reverse();

  return (
    <>
      <Table headers={["Date", "Steps", "Calories", "Active min", "Heart rate", "Source", ""]}>
        {newestFirst.map((record) => (
          <tr key={record.id}>
            <Td className="font-medium text-slate-900">{formatDate(record.record_date)}</Td>
            <Td>{record.steps.toLocaleString()}</Td>
            <Td>{record.calories}</Td>
            <Td>{record.active_minutes}</Td>
            <Td>{record.avg_heart_rate ?? "—"}</Td>
            <Td>
              <Badge tone={record.source === "device" ? "violet" : "gray"}>
                {record.source === "device" ? "Device" : "Manual"}
              </Badge>
            </Td>
            <Td className="text-right">
              <Button size="sm" variant="ghost" onClick={() => setRemoving(record)}>
                Delete
              </Button>
            </Td>
          </tr>
        ))}
      </Table>

      <ConfirmDialog
        open={Boolean(removing)}
        title="Delete this record?"
        message="This day's activity is removed from your history."
        confirmLabel="Delete"
        danger
        loading={pending}
        onConfirm={handleRemove}
        onCancel={() => setRemoving(null)}
      />
    </>
  );
}
