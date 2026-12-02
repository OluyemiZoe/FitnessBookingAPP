import { PLAN_KINDS } from "../../utils/constants";
import { cx, formatMoney } from "../../utils/format";
import Badge from "../ui/Badge";
import Button from "../ui/Button";

/** One plan a member can buy. */
export default function PlanCard({ plan, currency, canBuy, buying, onBuy, featured = false }) {
  const classes = plan.classes_included
    ? `${plan.classes_included} classes`
    : "Unlimited classes";

  return (
    <div
      className={cx(
        "flex flex-col rounded-3xl p-6 shadow-sm transition duration-300 hover:-translate-y-1 hover:shadow-xl motion-reduce:transform-none",
        featured
          ? "bg-linear-to-br from-violet-700 to-fuchsia-500 text-white shadow-violet-300/60"
          : "bg-white ring-1 ring-violet-100 shadow-violet-200/40"
      )}
    >
      <Badge tone={featured ? "gray" : "violet"}>{PLAN_KINDS[plan.kind]}</Badge>

      <h3 className="mt-3 text-lg font-semibold">{plan.name}</h3>

      <p className="mt-2 text-3xl font-bold">{formatMoney(plan.price_kobo, currency)}</p>

      <ul className={cx("mt-4 space-y-1 text-sm", featured ? "text-white/90" : "text-slate-600")}>
        <li>{classes}</li>
        <li>Valid for {plan.duration_days} days</li>
        {plan.description && <li>{plan.description}</li>}
      </ul>

      <Button
        className="mt-6"
        variant={featured ? "secondary" : "primary"}
        loading={buying}
        disabled={!canBuy}
        onClick={() => onBuy(plan)}
      >
        {canBuy ? "Buy this plan" : "Pay at the gym"}
      </Button>
    </div>
  );
}
