import { waitlistService } from "../services/waitlistService";
import { useAsyncData } from "./useAsyncData";

export function useWaitlist({ enabled = true } = {}) {
  const result = useAsyncData(
    () => (enabled ? waitlistService.mine() : Promise.resolve([])),
    [enabled]
  );

  return { ...result, entries: result.data || [] };
}
