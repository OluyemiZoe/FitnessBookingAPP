import { cx } from "../../utils/format";

export default function Select({ label, error, id, className = "", children, ...props }) {
  const selectId = id || props.name;

  return (
    <div className={className}>
      {label && (
        <label htmlFor={selectId} className="mb-1 block text-sm font-medium text-slate-700">
          {label}
        </label>
      )}

      <select
        id={selectId}
        className={cx(
          "block w-full rounded-md border-0 bg-white px-3 py-2 text-sm text-slate-900 shadow-xs ring-1 ring-inset focus:ring-2 focus:ring-inset focus:outline-none disabled:bg-slate-100",
          error ? "ring-red-400 focus:ring-red-500" : "ring-slate-300 hover:ring-violet-300 focus:ring-violet-600"
        )}
        {...props}
      >
        {children}
      </select>

      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  );
}
