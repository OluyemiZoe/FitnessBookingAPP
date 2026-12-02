import { useMemo } from "react";

import { classService } from "../services/classService";
import { useAsyncData } from "./useAsyncData";

/** Seats left in each class's next session, keyed by class id. */
export function useNextAvailability() {
  const result = useAsyncData(() => classService.nextAvailability(), []);

  const byClassId = useMemo(
    () => Object.fromEntries((result.data || []).map((item) => [item.fitness_class_id, item])),
    [result.data]
  );

  return { ...result, byClassId };
}
