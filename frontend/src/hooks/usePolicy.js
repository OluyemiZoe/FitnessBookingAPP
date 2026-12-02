import { planService } from "../services/planService";
import { useAsyncData } from "./useAsyncData";

const DEFAULT_POLICY = {
  require_membership: true,
  cancel_hours: 2,
  currency: "NGN",
  payments_enabled: false
};

/** The gym's booking rules (plans required? cancellation hours? online payments?). */
export function usePolicy() {
  const result = useAsyncData(() => planService.policy(), []);

  return { ...result, policy: result.data || DEFAULT_POLICY };
}
