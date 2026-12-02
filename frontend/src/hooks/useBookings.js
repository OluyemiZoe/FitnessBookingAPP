import { bookingService } from "../services/bookingService";
import { useAsyncData } from "./useAsyncData";

/**
 * The bookings the logged-in user may see (the API scopes them by role).
 * Pass `enabled: false` to wait, e.g. until a class has been chosen.
 */
export function useBookings(
  { status, fitness_class_id, booking_date } = {},
  { enabled = true } = {}
) {
  const result = useAsyncData(
    () =>
      enabled
        ? bookingService.list({ status, fitness_class_id, booking_date })
        : Promise.resolve([]),
    [enabled, status, fitness_class_id, booking_date]
  );

  return { ...result, bookings: result.data || [] };
}
