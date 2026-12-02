import { useState } from "react";

import { useAction } from "../../hooks/useAction";
import { userService } from "../../services/userService";
import { MIN_PASSWORD_LENGTH, ROLES, ROLE_LABELS } from "../../utils/constants";
import Button from "../ui/Button";
import Input from "../ui/Input";
import Modal from "../ui/Modal";
import Select from "../ui/Select";

/** Admin form to create an account with any role. */
export default function UserFormModal({ onClose, onSaved }) {
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    role: ROLES.INSTRUCTOR
  });
  const [errors, setErrors] = useState({});

  const { run, pending } = useAction((payload) => userService.create(payload), {
    successMessage: "User created"
  });

  function update(field) {
    return (event) => setForm((current) => ({ ...current, [field]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    const found = {};

    if (!form.name.trim()) found.name = "Enter a name";
    if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) found.email = "Enter a valid email";
    if (form.password.length < MIN_PASSWORD_LENGTH) {
      found.password = `Use at least ${MIN_PASSWORD_LENGTH} characters`;
    }

    setErrors(found);

    if (Object.keys(found).length > 0) return;

    const result = await run({
      name: form.name.trim(),
      email: form.email.trim(),
      password: form.password,
      role: form.role
    });

    if (result.ok) onSaved();
  }

  return (
    <Modal open title="New user" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <Input label="Name" name="name" value={form.name} onChange={update("name")} error={errors.name} />
        <Input
          label="Email"
          name="email"
          type="email"
          value={form.email}
          onChange={update("email")}
          error={errors.email}
        />
        <Input
          label="Temporary password"
          name="password"
          type="password"
          value={form.password}
          onChange={update("password")}
          error={errors.password}
        />
        <Select label="Role" name="role" value={form.role} onChange={update("role")}>
          {Object.values(ROLES).map((role) => (
            <option key={role} value={role}>
              {ROLE_LABELS[role]}
            </option>
          ))}
        </Select>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={pending}>
            Create user
          </Button>
        </div>
      </form>
    </Modal>
  );
}
