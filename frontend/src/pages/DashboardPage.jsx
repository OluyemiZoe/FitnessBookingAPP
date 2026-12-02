import AdminDashboard from "../components/dashboard/AdminDashboard";
import InstructorDashboard from "../components/dashboard/InstructorDashboard";
import StudentDashboard from "../components/dashboard/StudentDashboard";
import { useAuth } from "../hooks/useAuth";
import { ROLES } from "../utils/constants";

/** One dashboard per role. */
export default function DashboardPage() {
  const { user } = useAuth();

  if (user.role === ROLES.ADMIN) return <AdminDashboard />;
  if (user.role === ROLES.INSTRUCTOR) return <InstructorDashboard />;

  return <StudentDashboard />;
}
