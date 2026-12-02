import { useEffect, useRef } from "react";

import { GOOGLE_CLIENT_ID } from "../../config/env";

const SCRIPT_URL = "https://accounts.google.com/gsi/client";

let scriptPromise = null;

// Load Google's sign-in script once, however many buttons are shown.
function loadGoogleScript() {
  if (!scriptPromise) {
    scriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");

      script.src = SCRIPT_URL;
      script.async = true;
      script.onload = resolve;
      script.onerror = () => reject(new Error("Could not load Google sign-in"));

      document.head.appendChild(script);
    });
  }

  return scriptPromise;
}

/**
 * Google's own "Continue with Google" button. `onCredential(idToken)` runs
 * after the user picks an account. Renders nothing when no client id is set.
 */
export default function GoogleSignInButton({ onCredential, onError }) {
  const container = useRef(null);
  const callbacks = useRef({ onCredential, onError });

  callbacks.current = { onCredential, onError };

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return undefined;

    let cancelled = false;

    loadGoogleScript()
      .then(() => {
        if (cancelled || !container.current) return;

        window.google.accounts.id.initialize({
          client_id: GOOGLE_CLIENT_ID,
          callback: (response) => callbacks.current.onCredential(response.credential)
        });

        window.google.accounts.id.renderButton(container.current, {
          theme: "outline",
          size: "large",
          shape: "pill",
          text: "continue_with",
          width: 320
        });
      })
      .catch((error) => callbacks.current.onError?.(error.message));

    return () => {
      cancelled = true;
    };
  }, []);

  if (!GOOGLE_CLIENT_ID) return null;

  return <div ref={container} className="flex min-h-10 justify-center" />;
}
