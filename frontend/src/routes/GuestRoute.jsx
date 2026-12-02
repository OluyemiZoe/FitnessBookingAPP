import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "../hooks/useAuth";
import { homePathFor } from "../utils/constants";

/**
 * For the login / sign-up pages. Once logged in, the user goes back to the
 * page they were trying to reach, or to the home page of their role.
 */
export default function GuestRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (!loading && user) {
    const target = location.state?.from?.pathname || homePathFor(user.role);

    return <Navigate to={target} replace />;
  }

  return children;
}
