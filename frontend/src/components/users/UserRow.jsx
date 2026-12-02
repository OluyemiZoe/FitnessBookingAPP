import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { useAuth } from "../../hooks/useAuth";
import { userService } from "../../services/userService";
import { ROLES, ROLE_LABELS } from "../../utils/constants";
import Button from "../ui/Button";
import ConfirmDialog from "../ui/ConfirmDialog";
import { Td } from "../ui/Table";
import Select from "../ui/Select";

export default function UserRow({ user, onChanged }) {
  const { user: me } = useAuth();
  const [confirming, setConfirming] = useState(false);

  const isMe = me.id === user.id;

  const { run: changeRole, pending: changingRole } = useAction(
    (role) => userService.update(user.id, { role }),
    { successMessage: "Role updated" }
  );

  const { run: remove, pending: removing } = useAction(
    () => userService.remove(user.id),
    { successMessage: "User deleted" }
  );

  async function handleRoleChange(event) {
    const result = await changeRole(event.target.value);

    // Reload either way so the dropdown shows the real role again on failure.
    onChanged();

    return result;
  }

  async function handleDelete() {
    const result = await remove();

    if (result.ok) {
      setConfirming(false);
      onChanged();
    }
  }

  return (
    <tr>
      <Td className="font-medium text-slate-900">
        {user.name} {isMe && <span className="text-xs text-slate-400">(you)</span>}
      </Td>
      <Td>{user.email}</Td>
      <Td>
        <Select
          aria-label={`Role of ${user.name}`}
          value={user.role}
          onChange={handleRoleChange}
          disabled={changingRole}
          className="w-36"
        >
          {Object.values(ROLES).map((role) => (
            <option key={role} value={role}>
              {ROLE_LABELS[role]}
            </option>
          ))}
        </Select>
      </Td>
      <Td className="text-right">
        {!isMe && (
          <Button size="sm" variant="ghost" onClick={() => setConfirming(true)}>
            Delete
          </Button>
        )}

        <ConfirmDialog
          open={confirming}
          title={`Delete ${user.name}?`}
          message="Their bookings are deleted too, and any classes they teach become unassigned."
          confirmLabel="Delete user"
          danger
          loading={removing}
          onConfirm={handleDelete}
          onCancel={() => setConfirming(false)}
        />
      </Td>
    </tr>
  );
}
