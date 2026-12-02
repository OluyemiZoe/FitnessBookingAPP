import { STATUS_LABELS } from "../../utils/constants";
import Badge from "../ui/Badge";

const TONES = {
  pending: "amber",
  accepted: "green",
  declined: "red",
  cancelled: "gray",
  completed: "violet",
  expired: "gray"
};

export default function StatusBadge({ status }) {
  return <Badge tone={TONES[status] || "gray"}>{STATUS_LABELS[status] || status}</Badge>;
}
