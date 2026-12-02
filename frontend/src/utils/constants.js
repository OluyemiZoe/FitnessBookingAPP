export const ROLES = {
  STUDENT: "student",
  INSTRUCTOR: "instructor",
  ADMIN: "admin"
};

export const ROLE_LABELS = {
  student: "Student",
  instructor: "Instructor",
  admin: "Admin"
};

export const BOOKING_STATUS = {
  PENDING: "pending",
  ACCEPTED: "accepted",
  DECLINED: "declined",
  CANCELLED: "cancelled",
  COMPLETED: "completed",
  EXPIRED: "expired"
};

export const STATUS_LABELS = {
  pending: "Pending",
  accepted: "Accepted",
  declined: "Declined",
  cancelled: "Cancelled",
  completed: "Completed",
  expired: "Expired"
};

// Bookings in these states still hold a seat.
export const ACTIVE_STATUSES = ["pending", "accepted"];

export const MIN_PASSWORD_LENGTH = 8;

export const MAX_AVATAR_BYTES = 2 * 1024 * 1024;
export const AVATAR_TYPES = ["image/jpeg", "image/png", "image/webp"];

export const PLAN_KINDS = {
  monthly: "Monthly plan",
  pack: "Class pack"
};

export const DEVICE_KINDS = {
  phone: "Phone",
  watch: "Smartwatch",
  tracker: "Fitness tracker"
};

// Sessions a student aims to attend per month (drives the dashboard ring).
export const MONTHLY_GOAL = 8;

// Everyone lands on their dashboard after logging in.
export function homePathFor() {
  return "/dashboard";
}
