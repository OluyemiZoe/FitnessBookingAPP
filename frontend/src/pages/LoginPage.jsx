import { useState } from "react";
import { Link } from "react-router-dom";

import GoogleSection from "../components/auth/GoogleSection";
import AuthLayout from "../components/layout/AuthLayout";
import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import Input from "../components/ui/Input";
import { useAuth } from "../hooks/useAuth";

export default function LoginPage() {
  const { login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setPending(true);

    try {
      // On success the route guard redirects to the right page.
      await login(email.trim(), password);
    } catch (err) {
      setError(err.message);
      setPending(false);
    }
  }

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Log in to see your dashboard and bookings."
      footer={
        <>
          New here?{" "}
          <Link to="/register" className="font-medium text-violet-600 hover:underline">
            Create an account
          </Link>
        </>
      }
    >
      <Card>
        <form onSubmit={handleSubmit} className="space-y-4">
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

          <Input
            label="Password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />

          <div className="-mt-2 text-right">
            <Link to="/forgot-password" className="text-sm font-medium text-violet-600 hover:underline">
              Forgot password?
            </Link>
          </div>

          <Button type="submit" loading={pending} className="w-full">
            Log in
          </Button>
        </form>
      </Card>

      <GoogleSection />
    </AuthLayout>
  );
}
