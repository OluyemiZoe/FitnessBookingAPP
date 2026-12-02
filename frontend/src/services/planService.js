import { http } from "../api/httpClient";

let policyRequest = null;

export const planService = {
  // The booking rules rarely change, so ask once per page load.
  policy: () => {
    if (!policyRequest) {
      policyRequest = http.get("/policy").catch((error) => {
        policyRequest = null;
        throw error;
      });
    }

    return policyRequest;
  },

  list: () => http.get("/plans"),
  listAll: () => http.get("/admin/plans"),
  create: (payload) => http.post("/plans", payload),
  update: (id, payload) => http.put(`/plans/${id}`, payload),
  remove: (id) => http.delete(`/plans/${id}`)
};
