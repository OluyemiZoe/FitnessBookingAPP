import { Navigate, Route, Routes } from "react-router-dom";

import AppLayout from "../components/layout/AppLayout";
import DashboardPage from "../pages/DashboardPage";
import FitnessPage from "../pages/FitnessPage";
import AdminBookingsPage from "../pages/AdminBookingsPage";
import AdminClassesPage from "../pages/AdminClassesPage";
import AdminPlansPage from "../pages/AdminPlansPage";
import AdminUsersPage from "../pages/AdminUsersPage";
import ClassesPage from "../pages/ClassesPage";
import ForgotPasswordPage from "../pages/ForgotPasswordPage";
import LoginPage from "../pages/LoginPage";
import MyBookingsPage from "../pages/MyBookingsPage";
import MyPlanPage from "../pages/MyPlanPage";
import PaymentCallbackPage from "../pages/PaymentCallbackPage";
import PlansPage from "../pages/PlansPage";
import NotFoundPage from "../pages/NotFoundPage";
import ProfilePage from "../pages/ProfilePage";
import RegisterPage from "../pages/RegisterPage";
import TeachingPage from "../pages/TeachingPage";
import { useAuth } from "../hooks/useAuth";
import { ROLES } from "../utils/constants";
import GuestRoute from "./GuestRoute";
import ProtectedRoute from "./ProtectedRoute";

// Visitors start on the class list, logged-in users on their dashboard.
function HomeRedirect() {
  const { user, loading } = useAuth();

  if (loading) return null;

  return <Navigate to={user ? "/dashboard" : "/classes"} replace />;
}

export default function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<HomeRedirect />} />
        <Route path="/classes" element={<ClassesPage />} />
        <Route path="/plans" element={<PlansPage />} />
        <Route
          path="/payment/callback"
          element={<ProtectedRoute><PaymentCallbackPage /></ProtectedRoute>}
        />
        <Route
          path="/my-plan"
          element={<ProtectedRoute roles={[ROLES.STUDENT]}><MyPlanPage /></ProtectedRoute>}
        />
        <Route
          path="/admin/plans"
          element={<ProtectedRoute roles={[ROLES.ADMIN]}><AdminPlansPage /></ProtectedRoute>}
        />

        <Route path="/login" element={<GuestRoute><LoginPage /></GuestRoute>} />
        <Route path="/forgot-password" element={<GuestRoute><ForgotPasswordPage /></GuestRoute>} />
        <Route path="/register" element={<GuestRoute><RegisterPage /></GuestRoute>} />

        <Route
          path="/dashboard"
          element={<ProtectedRoute><DashboardPage /></ProtectedRoute>}
        />

        <Route
          path="/fitness"
          element={<ProtectedRoute><FitnessPage /></ProtectedRoute>}
        />

        <Route
          path="/profile"
          element={<ProtectedRoute><ProfilePage /></ProtectedRoute>}
        />

        <Route
          path="/my-bookings"
          element={<ProtectedRoute roles={[ROLES.STUDENT]}><MyBookingsPage /></ProtectedRoute>}
        />

        <Route
          path="/teaching"
          element={<ProtectedRoute roles={[ROLES.INSTRUCTOR]}><TeachingPage /></ProtectedRoute>}
        />

        <Route
          path="/admin/bookings"
          element={<ProtectedRoute roles={[ROLES.ADMIN]}><AdminBookingsPage /></ProtectedRoute>}
        />
        <Route
          path="/admin/classes"
          element={<ProtectedRoute roles={[ROLES.ADMIN]}><AdminClassesPage /></ProtectedRoute>}
        />
        <Route
          path="/admin/users"
          element={<ProtectedRoute roles={[ROLES.ADMIN]}><AdminUsersPage /></ProtectedRoute>}
        />

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
