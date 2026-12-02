import { planService } from "../services/planService";
import { useAsyncData } from "./useAsyncData";

/** Active plans (members) or every plan (admin). */
export function usePlans({ all = false } = {}) {
  const result = useAsyncData(() => (all ? planService.listAll() : planService.list()), [all]);

  return { ...result, plans: result.data || [] };
}
