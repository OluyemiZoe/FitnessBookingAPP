import { Navigate, useLocation } from "react-router-dom";

import Spinner from "../components/ui/Spinner";
import { useAuth } from "../hooks/useAuth";

/**
 * Only lets logged-in users in. Pass `roles` to restrict it further;
 * a user with the wrong role is sent to the class list.
 */
export default function ProtectedRoute({ roles, children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex justify-center py-24 text-violet-600">
        <Spinner className="h-8 w-8" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/classes" replace />;
  }

  return children;
}
