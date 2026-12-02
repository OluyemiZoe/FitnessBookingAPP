import { useState } from "react";

import { GOOGLE_CLIENT_ID } from "../../config/env";
import { useAuth } from "../../hooks/useAuth";
import Alert from "../ui/Alert";
import GoogleSignInButton from "../ui/GoogleSignInButton";

/** "or" divider + the Google button, shown only when Google is configured. */
export default function GoogleSection() {
  const { loginWithGoogle } = useAuth();
  const [error, setError] = useState("");

  if (!GOOGLE_CLIENT_ID) return null;

  async function handleCredential(credential) {
    setError("");

    try {
      // On success the route guard redirects to the right page.
      await loginWithGoogle(credential);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="mt-5 space-y-4">
      <div className="flex items-center gap-3 text-xs tracking-wide text-slate-400 uppercase">
        <span className="h-px flex-1 bg-slate-200" />
        or
        <span className="h-px flex-1 bg-slate-200" />
      </div>

      {error && <Alert tone="error">{error}</Alert>}

      <GoogleSignInButton onCredential={handleCredential} onError={setError} />
    </div>
  );
}
