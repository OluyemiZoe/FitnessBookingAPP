import { http } from "../api/httpClient";

export const classService = {
  list: () => http.get("/classes"),
  nextAvailability: () => http.get("/classes/next-availability"),
  byInstructor: (instructorId) => http.get(`/classes/instructor/${instructorId}`),
  availability: (id, bookingDate) =>
    http.get(`/classes/${id}/availability`, { booking_date: bookingDate }),
  cancellations: (id) => http.get(`/classes/${id}/cancellations`),
  cancelSession: (id, sessionDate, reason) =>
    http.post(`/classes/${id}/cancellations`, { session_date: sessionDate, reason: reason || null }),
  create: (payload) => http.post("/classes", payload),
  update: (id, payload) => http.put(`/classes/${id}`, payload),
  remove: (id) => http.delete(`/classes/${id}`)
};
