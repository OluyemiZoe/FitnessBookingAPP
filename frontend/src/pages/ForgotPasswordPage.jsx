import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import AuthLayout from "../components/layout/AuthLayout";
import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import Input from "../components/ui/Input";
import { useToast } from "../hooks/useToast";
import { authService } from "../services/authService";
import { MIN_PASSWORD_LENGTH } from "../utils/constants";

const RESEND_SECONDS = 60;

/** Step 1: enter your email. Step 2: enter the emailed code and a new password. */
export default function ForgotPasswordPage() {
  const navigate = useNavigate();
  const toast = useToast();

  const [step, setStep] = useState("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(0);

  // Count down until another code may be requested.
  useEffect(() => {
    if (secondsLeft <= 0) return undefined;

    const timer = setTimeout(() => setSecondsLeft((value) => value - 1), 1000);

    return () => clearTimeout(timer);
  }, [secondsLeft]);

  async function sendCode(event) {
    if (event) event.preventDefault();

    setError("");
    setPending(true);

    try {
      await authService.forgotPassword(email.trim());

      setStep("reset");
      setSecondsLeft(RESEND_SECONDS);
      toast.success("If that email is registered, a code is on its way.");
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  async function resetPassword(event) {
    event.preventDefault();

    const found = {};

    if (!/^\d{6}$/.test(code)) found.code = "Enter the 6-digit code from the email";
    if (password.length < MIN_PASSWORD_LENGTH) {
      found.password = `Use at least ${MIN_PASSWORD_LENGTH} characters`;
    }
    if (confirm !== password) found.confirm = "Passwords do not match";

    setErrors(found);
    setError("");

    if (Object.keys(found).length > 0) return;

    setPending(true);

    try {
      await authService.resetPassword(email.trim(), code, password);

      toast.success("Password reset. Log in with your new password.");
      navigate("/login", { replace: true });
    } catch (err) {
      setError(err.message);
      setPending(false);
    }
  }

  const backToLogin = (
    <Link to="/login" className="font-medium text-violet-600 hover:underline">
      Back to log in
    </Link>
  );

  if (step === "email") {
    return (
      <AuthLayout
        title="Forgot your password?"
        subtitle="Enter your email and we will send you a 6-digit code."
        footer={backToLogin}
      >
        <Card>
          <form onSubmit={sendCode} className="space-y-4">
            {error && <Alert tone="error">{error}</Alert>}

            <Input
              label="Email"
              name="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />

            <Button type="submit" loading={pending} className="w-full">
              Send code
            </Button>
          </form>
        </Card>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Enter your code"
      subtitle={`We sent a 6-digit code to ${email}. It expires in 10 minutes. Check your spam folder if you do not see it.`}
      footer={backToLogin}
    >
      <Card>
        <form onSubmit={resetPassword} className="space-y-4" noValidate>
          {error && <Alert tone="error">{error}</Alert>}

          <Input
            label="Verification code"
            name="code"
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={6}
            placeholder="123456"
            className="[&_input]:text-center [&_input]:text-xl [&_input]:font-semibold [&_input]:tracking-[0.4em]"
            value={code}
            onChange={(event) => setCode(event.target.value.replace(/\D/g, ""))}
            error={errors.code}
          />

          <Input
            label="New password"
            name="password"
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            error={errors.password}
            hint={`At least ${MIN_PASSWORD_LENGTH} characters`}
          />

          <Input
            label="Confirm new password"
            name="confirm"
            type="password"
            autoComplete="new-password"
            value={confirm}
            onChange={(event) => setConfirm(event.target.value)}
            error={errors.confirm}
          />

          <Button type="submit" loading={pending} className="w-full">
            Reset password
          </Button>
        </form>
      </Card>

      <div className="mt-4 flex items-center justify-between text-sm">
        <button
          type="button"
          onClick={() => {
            setStep("email");
            setError("");
            setErrors({});
          }}
          className="text-slate-600 hover:text-violet-700 hover:underline"
        >
          Use a different email
        </button>

        <Button
          variant="ghost"
          size="sm"
          disabled={secondsLeft > 0 || pending}
          onClick={() => sendCode()}
        >
          {secondsLeft > 0 ? `Resend code in ${secondsLeft}s` : "Resend code"}
        </Button>
      </div>
    </AuthLayout>
  );
}
