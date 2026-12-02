import { cx } from "../../utils/format";

export default function Card({ className = "", children }) {
  return (
    <div className={cx("rounded-3xl bg-white p-5 shadow-sm shadow-violet-200/40 ring-1 ring-violet-100", className)}>
      {children}
    </div>
  );
}
