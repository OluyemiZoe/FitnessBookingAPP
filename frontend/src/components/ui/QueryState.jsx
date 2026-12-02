import Button from "./Button";
import Spinner from "./Spinner";

/**
 * Shows a spinner while loading, an error with a retry button on failure,
 * an empty message when there is nothing to show, otherwise the children.
 */
export default function QueryState({
  loading,
  error,
  isEmpty = false,
  emptyMessage = "Nothing here yet.",
  onRetry,
  children
}) {
  if (loading) {
    return (
      <div className="flex justify-center py-16 text-violet-600">
        <Spinner className="h-8 w-8" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl bg-red-50 p-6 text-center ring-1 ring-red-200">
        <p className="text-sm text-red-700">{error.message}</p>
        {onRetry && (
          <Button variant="secondary" size="sm" className="mt-3" onClick={onRetry}>
            Try again
          </Button>
        )}
      </div>
    );
  }

  if (isEmpty) {
    return (
      <div className="rounded-xl bg-white p-10 text-center text-sm text-slate-500 ring-1 ring-slate-200">
        {emptyMessage}
      </div>
    );
  }

  return children;
}
