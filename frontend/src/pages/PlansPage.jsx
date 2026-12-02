import { useNavigate } from "react-router-dom";

import PageHeader from "../components/layout/PageHeader";
import MembershipCard from "../components/plans/MembershipCard";
import PlanCard from "../components/plans/PlanCard";
import Alert from "../components/ui/Alert";
import QueryState from "../components/ui/QueryState";
import { useAction } from "../hooks/useAction";
import { useAuth } from "../hooks/useAuth";
import { useMemberships } from "../hooks/useMemberships";
import { usePlans } from "../hooks/usePlans";
import { usePolicy } from "../hooks/usePolicy";
import { paymentService } from "../services/paymentService";
import { ROLES } from "../utils/constants";
import { useState } from "react";

export default function PlansPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const { plans, loading, error, reload } = usePlans();
  const { policy } = usePolicy();
  const { current } = useMemberships({ enabled: user?.role === ROLES.STUDENT });

  const [buyingId, setBuyingId] = useState(null);

  const { run: checkout } = useAction((planId) => paymentService.checkout(planId));

  async function handleBuy(plan) {
    if (!user) {
      navigate("/login", { state: { from: { pathname: "/plans" } } });
      return;
    }

    setBuyingId(plan.id);

    const result = await checkout(plan.id);

    if (result.ok) {
      // Off to Paystack to pay; it brings the member back to /payment/callback.
      window.location.assign(result.data.authorization_url);
      return;
    }

    setBuyingId(null);
  }

  return (
    <>
      <PageHeader
        title="Plans"
        description="Choose a plan, then book as many classes as it includes."
      />

      <div className="space-y-6">
        {user?.role === ROLES.STUDENT && <MembershipCard membership={current} />}

        {!policy.payments_enabled && (
          <Alert>
            Online payment is not switched on yet. Choose a plan and pay at the gym, and the team will
            activate it for you.
          </Alert>
        )}

        <QueryState
          loading={loading}
          error={error}
          onRetry={reload}
          isEmpty={plans.length === 0}
          emptyMessage="No plans are available yet. Please check back soon."
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {plans.map((plan, index) => (
              <PlanCard
                key={plan.id}
                plan={plan}
                currency={policy.currency}
                featured={index === 1 && plans.length > 2}
                canBuy={policy.payments_enabled && user?.role !== ROLES.ADMIN}
                buying={buyingId === plan.id}
                onBuy={handleBuy}
              />
            ))}
          </div>
        </QueryState>
      </div>
    </>
  );
}
