import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import Spinner from "../components/ui/Spinner";
import { paymentService } from "../services/paymentService";
import { formatDate } from "../utils/format";

/** Where Paystack sends the member after paying. We ask the server to confirm it. */
export default function PaymentCallbackPage() {
  const [params] = useSearchParams();
  const reference = params.get("reference") || params.get("trxref");

  const [state, setState] = useState({ status: "checking", membership: null, message: "" });

  const verify = useCallback(() => {
    if (!reference) {
      setState({ status: "failed", membership: null, message: "No payment reference was found." });
      return undefined;
    }

    let cancelled = false;

    setState({ status: "checking", membership: null, message: "" });

    paymentService
      .verify(reference)
      .then((membership) => {
        if (!cancelled) setState({ status: "success", membership, message: "" });
      })
      .catch((error) => {
        if (!cancelled) setState({ status: "failed", membership: null, message: error.message });
      });

    return () => {
      cancelled = true;
    };
  }, [reference]);

  useEffect(() => verify(), [verify]);

  return (
    <div className="mx-auto max-w-md py-8">
      <Card className="text-center">
        {state.status === "checking" && (
          <>
            <div className="flex justify-center text-violet-600">
              <Spinner className="h-10 w-10" />
            </div>
            <p className="mt-4 text-slate-600">Confirming your payment…</p>
          </>
        )}

        {state.status === "success" && (
          <>
            <p className="text-5xl">🎉</p>
            <h1 className="mt-3 text-2xl font-bold text-slate-900">Payment received</h1>
            <p className="mt-2 text-slate-600">
              Your <strong>{state.membership.plan_name}</strong> is active until{" "}
              {formatDate(state.membership.end_date)}.
            </p>

            <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:justify-center">
              <Link to="/classes">
                <Button className="w-full">Book a class</Button>
              </Link>
              <Link to="/my-plan">
                <Button variant="secondary" className="w-full">
                  View my plan
                </Button>
              </Link>
            </div>
          </>
        )}

        {state.status === "failed" && (
          <>
            <h1 className="text-xl font-bold text-slate-900">We could not confirm the payment</h1>
            <div className="mt-4 text-left">
              <Alert tone="error">{state.message}</Alert>
            </div>
            <p className="mt-3 text-sm text-slate-500">
              If money left your account, do not pay again: it can take a minute to confirm.
            </p>

            <div className="mt-6 flex flex-col gap-2 sm:flex-row sm:justify-center">
              <Button onClick={verify}>Check again</Button>
              <Link to="/plans">
                <Button variant="secondary" className="w-full">
                  Back to plans
                </Button>
              </Link>
            </div>
          </>
        )}
      </Card>
    </div>
  );
}
