import { useCallback, useState } from "react";

import { useToast } from "./useToast";

/**
 * Wrap an API call that changes something (a button click, a form submit).
 * Tracks `pending`, shows an error toast on failure, and an optional success
 * toast. `run(...)` resolves to { ok, data } and never throws.
 */
export function useAction(action, { successMessage } = {}) {
  const toast = useToast();
  const [pending, setPending] = useState(false);

  const run = useCallback(
    async (...args) => {
      setPending(true);

      try {
        const data = await action(...args);

        if (successMessage) toast.success(successMessage);

        return { ok: true, data };
      } catch (error) {
        toast.error(error.message || "Something went wrong");

        return { ok: false, error };
      } finally {
        setPending(false);
      }
    },
    [action, successMessage, toast]
  );

  return { run, pending };
}
