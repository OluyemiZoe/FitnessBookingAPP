import { Link } from "react-router-dom";

import { formatDate } from "../../utils/format";
import Button from "../ui/Button";
import Card from "../ui/Card";

/** The member's current plan: classes left and when it ends. */
export default function MembershipCard({ membership }) {
  if (!membership) {
    return (
      <Card>
        <h2 className="text-base font-semibold text-slate-900">Your plan</h2>
        <p className="mt-2 text-sm text-slate-600">
          You do not have an active plan. Pick one to start booking classes.
        </p>
        <Link to="/plans" className="mt-4 block">
          <Button className="w-full">See plans</Button>
        </Link>
      </Card>
    );
  }

  const unlimited = membership.credits_total === null;
  const used = membership.credits_used;
  const total = membership.credits_total;
  const percent = unlimited ? 100 : Math.min(100, Math.round((used / total) * 100));

  return (
    <Card>
      <h2 className="text-base font-semibold text-slate-900">Your plan</h2>
      <p className="mt-1 text-lg font-bold text-violet-700">{membership.plan_name}</p>

      <p className="mt-3 text-sm text-slate-600">
        {unlimited ? "Unlimited classes" : `${membership.credits_left} of ${total} classes left`}
      </p>

      <div className="mt-2 h-2 overflow-hidden rounded-full bg-violet-100">
        <div
          className="h-full rounded-full bg-linear-to-r from-violet-500 to-fuchsia-500 transition-all duration-500"
          style={{ width: `${unlimited ? 100 : percent}%` }}
        />
      </div>

      <p className="mt-3 text-xs text-slate-500">Valid until {formatDate(membership.end_date)}</p>
    </Card>
  );
}
