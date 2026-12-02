import { useMemo } from "react";

import { userService } from "../services/userService";
import { useAsyncData } from "./useAsyncData";

/** Admin only: the list of users, optionally of one role. */
export function useUsers(role, { enabled = true } = {}) {
  const result = useAsyncData(
    () => (enabled ? userService.list(role) : Promise.resolve([])),
    [enabled, role]
  );

  const users = result.data || [];

  const byId = useMemo(
    () => Object.fromEntries(users.map((item) => [item.id, item])),
    [users]
  );

  return { ...result, users, byId };
}
