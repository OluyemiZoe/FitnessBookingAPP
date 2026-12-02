import { fitnessService } from "../services/fitnessService";
import { addDays, todayISO } from "../utils/format";
import { useAsyncData } from "./useAsyncData";

/** Daily activity records for the last `days` days (oldest first). */
export function useActivity(days) {
  const start = addDays(todayISO(), -(days - 1));

  const result = useAsyncData(() => fitnessService.activity(start), [start]);

  return { ...result, records: result.data || [] };
}
