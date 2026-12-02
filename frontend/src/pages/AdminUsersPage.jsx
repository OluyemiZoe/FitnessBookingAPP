import { useState } from "react";

import PageHeader from "../components/layout/PageHeader";
import Button from "../components/ui/Button";
import QueryState from "../components/ui/QueryState";
import Select from "../components/ui/Select";
import { Table } from "../components/ui/Table";
import UserFormModal from "../components/users/UserFormModal";
import UserRow from "../components/users/UserRow";
import { useUsers } from "../hooks/useUsers";
import { ROLES, ROLE_LABELS } from "../utils/constants";

export default function AdminUsersPage() {
  const [role, setRole] = useState("");
  const [creating, setCreating] = useState(false);

  const { users, loading, error, reload } = useUsers(role || undefined);

  return (
    <>
      <PageHeader
        title="Users"
        description="Create instructors and admins, and change anyone's role."
        actions={
          <>
            <Select aria-label="Filter by role" value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="">All roles</option>
              {Object.values(ROLES).map((value) => (
                <option key={value} value={value}>
                  {ROLE_LABELS[value]}
                </option>
              ))}
            </Select>
            <Button onClick={() => setCreating(true)}>New user</Button>
          </>
        }
      />

      <QueryState
        loading={loading}
        error={error}
        onRetry={reload}
        isEmpty={users.length === 0}
        emptyMessage="No users found."
      >
        <Table headers={["Name", "Email", "Role", ""]}>
          {users.map((user) => (
            <UserRow key={user.id} user={user} onChanged={reload} />
          ))}
        </Table>
      </QueryState>

      {creating && (
        <UserFormModal
          onClose={() => setCreating(false)}
          onSaved={() => {
            setCreating(false);
            reload();
          }}
        />
      )}
    </>
  );
}
