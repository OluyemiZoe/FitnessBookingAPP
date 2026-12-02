import { http } from "../api/httpClient";

export const fitnessService = {
  devices: () => http.get("/devices"),
  connectDevice: (name, kind) => http.post("/devices", { name, kind }),
  disconnectDevice: (id) => http.delete(`/devices/${id}`),

  activity: (start, end) => http.get("/activity", { start, end }),
  logActivity: (date, values) => http.put(`/activity/${date}`, values),
  removeActivity: (id) => http.delete(`/activity/${id}`)
};
