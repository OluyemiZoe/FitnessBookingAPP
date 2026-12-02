export function cx(...parts) {
  return parts.filter(Boolean).join(" ");
}

// A Date as YYYY-MM-DD in the user's own timezone (what <input type="date"> uses).
export function toISO(date) {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");

  return `${date.getFullYear()}-${month}-${day}`;
}

export function todayISO() {
  return toISO(new Date());
}

function parseISO(iso) {
  const [year, month, day] = iso.split("-").map(Number);

  return new Date(year, month - 1, day);
}

export function addDays(iso, days) {
  const date = parseISO(iso);

  date.setDate(date.getDate() + days);

  return toISO(date);
}

export function weekdayShort(iso) {
  return parseISO(iso).toLocaleDateString(undefined, { weekday: "short" });
}

export function dayNumber(iso) {
  return parseISO(iso).getDate();
}

export function monthShort(iso) {
  return parseISO(iso).toLocaleDateString(undefined, { month: "short" });
}

export function monthYear(iso) {
  return parseISO(iso).toLocaleDateString(undefined, { month: "long", year: "numeric" });
}

export function greeting() {
  const hour = new Date().getHours();

  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";

  return "Good evening";
}

// "2026-12-01" -> "Tue, 1 Dec 2026". Built from the parts so the timezone
// can never shift the day.
export function formatDate(iso) {
  if (!iso) return "";

  const [year, month, day] = iso.split("-").map(Number);

  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric"
  });
}

// "18:30:00" -> "6:30 PM"
export function formatTime(value) {
  if (!value) return "";

  const [hours, minutes] = value.split(":").map(Number);
  const date = new Date();

  date.setHours(hours, minutes, 0, 0);

  return date.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
}

export function formatTimeRange(start, end) {
  if (!start) return "";

  return end ? `${formatTime(start)} – ${formatTime(end)}` : formatTime(start);
}

// "Today", "Tomorrow", otherwise "Tue, 1 Dec".
export function relativeDay(iso) {
  const today = todayISO();

  if (iso === today) return "Today";
  if (iso === addDays(today, 1)) return "Tomorrow";

  return parseISO(iso).toLocaleDateString(undefined, {
    weekday: "short",
    day: "numeric",
    month: "short"
  });
}

// 1800000 kobo -> "₦18,000.00" (the symbol follows the browser's language).
export function formatMoney(kobo, currency = "NGN") {
  return new Intl.NumberFormat(undefined, { style: "currency", currency }).format((kobo || 0) / 100);
}

export const WEEKDAY_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

// [0, 2, 4] -> "Mon · Wed · Fri"; empty -> "Every day"
export function formatDays(days) {
  if (!days || days.length === 0) return "Every day";

  return [...days].sort().map((day) => WEEKDAY_SHORT[day]).join(" · ");
}
