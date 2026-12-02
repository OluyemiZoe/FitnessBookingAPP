import { useState } from "react";
import { Link } from "react-router-dom";

import GoogleSection from "../components/auth/GoogleSection";
import AuthLayout from "../components/layout/AuthLayout";
import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import Input from "../components/ui/Input";
import { useAuth } from "../hooks/useAuth";
import { MIN_PASSWORD_LENGTH } from "../utils/constants";

export default function RegisterPage() {
  const { register } = useAuth();

  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  function update(field) {
    return (event) => setForm((current) => ({ ...current, [field]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    const found = {};

    if (!form.name.trim()) found.name = "Enter your name";
    if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) found.email = "Enter a valid email";
    if (form.password.length < MIN_PASSWORD_LENGTH) {
      found.password = `Use at least ${MIN_PASSWORD_LENGTH} characters`;
    }
    if (form.confirm !== form.password) found.confirm = "Passwords do not match";

    setErrors(found);
    setError("");

    if (Object.keys(found).length > 0) return;

    setPending(true);

    try {
      // On success the route guard redirects to the right page.
      await register(form.name.trim(), form.email.trim(), form.password);
    } catch (err) {
      setError(err.message);
      setPending(false);
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Join to book classes and track your sessions."
      footer={
        <>
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-violet-600 hover:underline">
            Log in
          </Link>
        </>
      }
    >
      <Card>
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {error && <Alert tone="error">{error}</Alert>}

          <Input label="Name" name="name" autoComplete="name" value={form.name} onChange={update("name")} error={errors.name} />
          <Input
            label="Email"
            name="email"
            type="email"
            autoComplete="email"
            value={form.email}
            onChange={update("email")}
            error={errors.email}
          />
          <Input
            label="Password"
            name="password"
            type="password"
            autoComplete="new-password"
            value={form.password}
            onChange={update("password")}
            error={errors.password}
            hint={`At least ${MIN_PASSWORD_LENGTH} characters`}
          />
          <Input
            label="Confirm password"
            name="confirm"
            type="password"
            autoComplete="new-password"
            value={form.confirm}
            onChange={update("confirm")}
            error={errors.confirm}
          />

          <Button type="submit" loading={pending} className="w-full">
            Sign up
          </Button>
        </form>
      </Card>

      <GoogleSection />
    </AuthLayout>
  );
}
