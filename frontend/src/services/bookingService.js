import { http } from "../api/httpClient";

export const bookingService = {
  list: (filters = {}) => http.get("/bookings", filters),
  create: (payload) => http.post("/bookings", payload),
  reschedule: (id, payload) => http.patch(`/bookings/${id}`, payload),
  accept: (id) => http.post(`/bookings/${id}/accept`),
  decline: (id) => http.post(`/bookings/${id}/decline`),
  cancel: (id) => http.post(`/bookings/${id}/cancel`),
  remove: (id) => http.delete(`/bookings/${id}`)
};
