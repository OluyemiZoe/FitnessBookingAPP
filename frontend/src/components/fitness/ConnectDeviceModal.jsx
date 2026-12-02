import { useState } from "react";

import { API_URL } from "../../config/env";
import { useAction } from "../../hooks/useAction";
import { useToast } from "../../hooks/useToast";
import { fitnessService } from "../../services/fitnessService";
import { DEVICE_KINDS } from "../../utils/constants";
import { todayISO } from "../../utils/format";
import Alert from "../ui/Alert";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";
import Select from "../ui/Select";

/** Two steps: name the device, then show its one-time pairing token. */
export default function ConnectDeviceModal({ onClose, onConnected }) {
  const toast = useToast();

  const [name, setName] = useState("");
  const [kind, setKind] = useState("phone");
  const [created, setCreated] = useState(null);

  const { run, pending } = useAction((deviceName, deviceKind) =>
    fitnessService.connectDevice(deviceName, deviceKind)
  );

  async function handleSubmit(event) {
    event.preventDefault();

    const result = await run(name.trim(), kind);

    if (result.ok) setCreated(result.data);
  }

  async function copy(text, label) {
    try {
      await navigator.clipboard.writeText(text);
      toast.success(`${label} copied`);
    } catch {
      toast.error("Could not copy. Select the text and copy it by hand.");
    }
  }

  function finish() {
    onConnected();
  }

  if (created) {
    const example = `{"records":[{"record_date":"${todayISO()}","steps":8200,"calories":410,"active_minutes":45}]}`;

    const curl = `curl -X POST ${API_URL}/sync/activity \\\n  -H "Content-Type: application/json" \\\n  -H "X-Device-Token: ${created.token}" \\\n  -d '${example}'`;

    return (
      <Modal
        open
        title={`${created.name} is connected`}
        onClose={finish}
        footer={<Button onClick={finish}>Done</Button>}
      >
        <div className="space-y-4 text-sm">
          <Alert tone="info">
            Copy this pairing token now. For your security it is shown only once.
          </Alert>

          <div>
            <p className="mb-1 font-medium text-slate-700">Pairing token</p>
            <div className="flex gap-2">
              <code className="min-w-0 flex-1 rounded-lg bg-slate-100 px-3 py-2 text-xs break-all">{created.token}</code>
              <Button size="sm" variant="secondary" onClick={() => copy(created.token, "Token")}>
                Copy
              </Button>
            </div>
          </div>

          <div>
            <p className="mb-1 font-medium text-slate-700">How the device sends data</p>
            <p className="text-slate-600">
              Phones and watches do not push health data to a website by themselves. Use an automation or
              companion app on the device (for example iOS Shortcuts, or HTTP Shortcuts / Tasker on Android)
              to send a POST request to <code className="text-xs">{API_URL}/sync/activity</code> with the
              header <code className="text-xs">X-Device-Token</code>. Test it from a computer:
            </p>

            <pre className="mt-2 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-100">{curl}</pre>

            <Button size="sm" variant="secondary" className="mt-2" onClick={() => copy(curl, "Command")}>
              Copy command
            </Button>
          </div>
        </div>
      </Modal>
    );
  }

  return (
    <Modal open title="Connect a device" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          label="Device name"
          name="device"
          placeholder="e.g. My iPhone"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
        />

        <Select label="Type" value={kind} onChange={(e) => setKind(e.target.value)}>
          {Object.entries(DEVICE_KINDS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </Select>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={pending} disabled={!name.trim()}>
            Connect
          </Button>
        </div>
      </form>
    </Modal>
  );
}
