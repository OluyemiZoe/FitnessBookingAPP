import { useState } from "react";

import PageHeader from "../components/layout/PageHeader";
import GrantPlanModal from "../components/plans/GrantPlanModal";
import PlanFormModal from "../components/plans/PlanFormModal";
import Badge from "../components/ui/Badge";
import Button from "../components/ui/Button";
import ConfirmDialog from "../components/ui/ConfirmDialog";
import QueryState from "../components/ui/QueryState";
import { Table, Td } from "../components/ui/Table";
import { useAction } from "../hooks/useAction";
import { useAsyncData } from "../hooks/useAsyncData";
import { usePlans } from "../hooks/usePlans";
import { usePolicy } from "../hooks/usePolicy";
import { useUsers } from "../hooks/useUsers";
import { paymentService } from "../services/paymentService";
import { planService } from "../services/planService";
import { PLAN_KINDS, ROLES } from "../utils/constants";
import { formatDate, formatMoney } from "../utils/format";

const STATUS_TONES = { success: "green", pending: "amber", failed: "red" };

export default function AdminPlansPage() {
  const { plans, loading, error, reload } = usePlans({ all: true });
  const { policy } = usePolicy();
  const { users, byId: usersById } = useUsers();
  const payments = useAsyncData(() => paymentService.recentPayments(), []);

  // null = closed, {} = creating, {plan} = editing
  const [form, setForm] = useState(null);
  const [granting, setGranting] = useState(false);
  const [deleting, setDeleting] = useState(null);

  const { run: remove, pending } = useAction((id) => planService.remove(id), {
    successMessage: "Plan deleted"
  });

  async function handleDelete() {
    const result = await remove(deleting.id);

    if (result.ok) {
      setDeleting(null);
      reload();
    }
  }

  const students = users.filter((user) => user.role === ROLES.STUDENT);
  const money = (kobo) => formatMoney(kobo, policy.currency);

  const revenue = (payments.data || [])
    .filter((payment) => payment.status === "success")
    .reduce((total, payment) => total + payment.amount_kobo, 0);

  return (
    <>
      <PageHeader
        title="Plans & payments"
        description="Create the plans members can buy, activate plans paid at the gym, and review payments."
        actions={
          <>
            <Button variant="secondary" onClick={() => setGranting(true)}>
              Activate a plan
            </Button>
            <Button onClick={() => setForm({})}>New plan</Button>
          </>
        }
      />

      <div className="space-y-8">
        <QueryState
          loading={loading}
          error={error}
          onRetry={reload}
          isEmpty={plans.length === 0}
          emptyMessage="No plans yet. Create the first one."
        >
          <Table headers={["Plan", "Type", "Price", "Classes", "Valid for", "Status", ""]}>
            {plans.map((plan) => (
              <tr key={plan.id}>
                <Td className="font-medium text-slate-900">{plan.name}</Td>
                <Td>{PLAN_KINDS[plan.kind]}</Td>
                <Td>{money(plan.price_kobo)}</Td>
                <Td>{plan.classes_included ?? "Unlimited"}</Td>
                <Td>{plan.duration_days} days</Td>
                <Td>
                  <Badge tone={plan.is_active ? "green" : "gray"}>{plan.is_active ? "On sale" : "Hidden"}</Badge>
                </Td>
                <Td className="text-right">
                  <div className="flex justify-end gap-2">
                    <Button size="sm" variant="secondary" onClick={() => setForm({ plan })}>
                      Edit
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => setDeleting(plan)}>
                      Delete
                    </Button>
                  </div>
                </Td>
              </tr>
            ))}
          </Table>
        </QueryState>

        <section>
          <div className="mb-3 flex items-baseline justify-between">
            <h2 className="text-base font-semibold text-slate-900">Recent payments</h2>
            <span className="text-sm text-slate-500">Received: {money(revenue)}</span>
          </div>

          <QueryState
            loading={payments.loading}
            error={payments.error}
            onRetry={payments.reload}
            isEmpty={(payments.data || []).length === 0}
            emptyMessage="No payments yet."
          >
            <Table headers={["Date", "Member", "Plan", "Amount", "Method", "Status"]}>
              {(payments.data || []).map((payment) => (
                <tr key={payment.id}>
                  <Td>{formatDate(payment.created_at.slice(0, 10))}</Td>
                  <Td>{usersById[payment.user_id]?.name ?? "Deleted member"}</Td>
                  <Td className="font-medium text-slate-900">{payment.plan_name}</Td>
                  <Td>{money(payment.amount_kobo)}</Td>
                  <Td>{payment.provider === "manual" ? "At the gym" : "Paystack"}</Td>
                  <Td>
                    <Badge tone={STATUS_TONES[payment.status] || "gray"}>{payment.status}</Badge>
                  </Td>
                </tr>
              ))}
            </Table>
          </QueryState>
        </section>
      </div>

      {form && (
        <PlanFormModal
          plan={form.plan}
          onClose={() => setForm(null)}
          onSaved={() => {
            setForm(null);
            reload();
          }}
        />
      )}

      {granting && (
        <GrantPlanModal
          students={students}
          plans={plans.filter((plan) => plan.is_active)}
          onClose={() => setGranting(false)}
          onSaved={() => {
            setGranting(false);
            payments.reload();
          }}
        />
      )}

      <ConfirmDialog
        open={Boolean(deleting)}
        title={`Delete ${deleting?.name}?`}
        message="Members who already bought it keep their plan. It just disappears from sale. To hide it temporarily, edit it and untick 'Available to buy' instead."
        confirmLabel="Delete plan"
        danger
        loading={pending}
        onConfirm={handleDelete}
        onCancel={() => setDeleting(null)}
      />
    </>
  );
}
