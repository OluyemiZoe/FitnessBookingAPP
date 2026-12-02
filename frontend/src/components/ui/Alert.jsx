import { cx } from "../../utils/format";

const TONES = {
  error: "bg-red-50 text-red-700 ring-red-200",
  info: "bg-violet-50 text-violet-700 ring-violet-200",
  success: "bg-emerald-50 text-emerald-700 ring-emerald-200"
};

export default function Alert({ tone = "info", children }) {
  return (
    <div role="alert" className={cx("rounded-md p-3 text-sm ring-1", TONES[tone])}>
      {children}
    </div>
  );
}
