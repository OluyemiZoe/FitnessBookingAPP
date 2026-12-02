import { useMemo } from "react";

import { paymentService } from "../services/paymentService";
import { useAsyncData } from "./useAsyncData";

/** My plans. `current` is the active one ending soonest (or null). */
export function useMemberships({ enabled = true } = {}) {
  const result = useAsyncData(
    () => (enabled ? paymentService.myMemberships() : Promise.resolve([])),
    [enabled]
  );

  const memberships = result.data || [];

  const current = useMemo(() => {
    const active = memberships.filter((m) => m.is_active);

    active.sort((a, b) => a.end_date.localeCompare(b.end_date));

    return active[0] || null;
  }, [memberships]);

  return { ...result, memberships, current };
}
