import { http } from "../api/httpClient";

export const waitlistService = {
  join: (fitnessClassId, bookingDate) =>
    http.post("/waitlist", { fitness_class_id: fitnessClassId, booking_date: bookingDate }),

  mine: () => http.get("/waitlist/me"),
  leave: (id) => http.delete(`/waitlist/${id}`)
};
