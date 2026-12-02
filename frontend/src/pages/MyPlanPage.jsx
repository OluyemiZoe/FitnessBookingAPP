import { Link } from "react-router-dom";

import PageHeader from "../components/layout/PageHeader";
import MembershipCard from "../components/plans/MembershipCard";
import Badge from "../components/ui/Badge";
import Button from "../components/ui/Button";
import QueryState from "../components/ui/QueryState";
import { Table, Td } from "../components/ui/Table";
import { useAsyncData } from "../hooks/useAsyncData";
import { useMemberships } from "../hooks/useMemberships";
import { usePolicy } from "../hooks/usePolicy";
import { paymentService } from "../services/paymentService";
import { formatDate, formatMoney } from "../utils/format";

const STATUS_TONES = { success: "green", pending: "amber", failed: "red" };

export default function MyPlanPage() {
  const { memberships, current, loading, error, reload } = useMemberships();
  const { policy } = usePolicy();
  const payments = useAsyncData(() => paymentService.myPayments(), []);

  const past = memberships.filter((m) => m !== current);

  return (
    <>
      <PageHeader
        title="My plan"
        description="Your plans, classes left, and payment history."
        actions={
          <Link to="/plans">
            <Button>Buy a plan</Button>
          </Link>
        }
      />

      <div className="space-y-8">
        <QueryState loading={loading} error={error} onRetry={reload}>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <MembershipCard membership={current} />

            {past.map((membership) => (
              <div key={membership.id} className="rounded-3xl bg-white/60 p-5 ring-1 ring-slate-200">
                <p className="font-semibold text-slate-700">{membership.plan_name}</p>
                <p className="mt-1 text-sm text-slate-500">
                  {membership.credits_total === null
                    ? "Unlimited"
                    : `${membership.credits_used} of ${membership.credits_total} classes used`}
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  {formatDate(membership.start_date)} to {formatDate(membership.end_date)}
                </p>
              </div>
            ))}
          </div>
        </QueryState>

        <section>
          <h2 className="mb-3 text-base font-semibold text-slate-900">Payments</h2>

          <QueryState
            loading={payments.loading}
            error={payments.error}
            onRetry={payments.reload}
            isEmpty={(payments.data || []).length === 0}
            emptyMessage="No payments yet."
          >
            <Table headers={["Date", "Plan", "Amount", "Method", "Status"]}>
              {(payments.data || []).map((payment) => (
                <tr key={payment.id}>
                  <Td>{formatDate(payment.created_at.slice(0, 10))}</Td>
                  <Td className="font-medium text-slate-900">{payment.plan_name}</Td>
                  <Td>{formatMoney(payment.amount_kobo, payment.currency || policy.currency)}</Td>
                  <Td>{payment.provider === "manual" ? "Paid at the gym" : "Paystack"}</Td>
                  <Td>
                    <Badge tone={STATUS_TONES[payment.status] || "gray"}>{payment.status}</Badge>
                  </Td>
                </tr>
              ))}
            </Table>
          </QueryState>
        </section>
      </div>
    </>
  );
}
