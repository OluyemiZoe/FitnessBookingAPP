import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { fitnessService } from "../../services/fitnessService";
import { DEVICE_KINDS } from "../../utils/constants";
import Button from "../ui/Button";
import Card from "../ui/Card";
import ConfirmDialog from "../ui/ConfirmDialog";
import Icon from "../ui/Icon";

const KIND_ICONS = { phone: "phone", watch: "watch", tracker: "pulse" };

function lastSync(device) {
  return device.last_sync_at
    ? `Last sync ${new Date(device.last_sync_at).toLocaleString()}`
    : "Not synced yet";
}

export default function DevicesCard({ devices, onConnect, onChanged }) {
  const [removing, setRemoving] = useState(null);

  const { run, pending } = useAction((id) => fitnessService.disconnectDevice(id), {
    successMessage: "Device disconnected"
  });

  async function handleRemove() {
    const result = await run(removing.id);

    if (result.ok) {
      setRemoving(null);
      onChanged();
    }
  }

  return (
    <Card>
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-base font-semibold text-slate-900">Connected devices</h2>
        <Button size="sm" onClick={onConnect}>
          Connect a device
        </Button>
      </div>

      {devices.length === 0 ? (
        <p className="rounded-2xl bg-violet-50/60 p-4 text-sm text-slate-500">
          No devices yet. Connect your phone or watch to keep your activity history up to date.
        </p>
      ) : (
        <ul className="space-y-2">
          {devices.map((device) => (
            <li
              key={device.id}
              className="group flex items-center gap-3 rounded-2xl bg-violet-50/60 p-3 transition hover:bg-violet-100/70"
            >
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-white text-violet-600 shadow-sm">
                <Icon name={KIND_ICONS[device.kind] || "pulse"} />
              </span>

              <div className="min-w-0 flex-1">
                <p className="truncate font-medium text-slate-900">{device.name}</p>
                <p className="truncate text-xs text-slate-500">
                  {DEVICE_KINDS[device.kind]} · {lastSync(device)}
                </p>
              </div>

              <Button size="sm" variant="ghost" onClick={() => setRemoving(device)}>
                Disconnect
              </Button>
            </li>
          ))}
        </ul>
      )}

      <ConfirmDialog
        open={Boolean(removing)}
        title={`Disconnect ${removing?.name}?`}
        message="It will stop syncing. Activity it already sent stays in your history."
        confirmLabel="Disconnect"
        danger
        loading={pending}
        onConfirm={handleRemove}
        onCancel={() => setRemoving(null)}
      />
    </Card>
  );
}
