import { http } from "../api/httpClient";

export const paymentService = {
  // Returns { authorization_url, reference }: send the person to the URL.
  checkout: (planId) =>
    http.post("/payments/checkout", {
      plan_id: planId,
      callback_url: `${window.location.origin}/payment/callback`
    }),

  verify: (reference) => http.post("/payments/verify", { reference }),

  myMemberships: () => http.get("/memberships/me"),
  myPayments: () => http.get("/payments/me"),

  // Admin
  grantPlan: (userId, planId) => http.post("/admin/memberships", { user_id: userId, plan_id: planId }),
  recentPayments: () => http.get("/admin/payments")
};
