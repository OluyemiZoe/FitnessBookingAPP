import { useMemo, useState } from "react";

import BookingsTable from "../components/bookings/BookingsTable";
import PageHeader from "../components/layout/PageHeader";
import QueryState from "../components/ui/QueryState";
import { useAsyncData } from "../hooks/useAsyncData";
import { useAuth } from "../hooks/useAuth";
import { useBookings } from "../hooks/useBookings";
import { classService } from "../services/classService";
import { cx } from "../utils/format";

export default function TeachingPage() {
  const { user } = useAuth();

  const myClasses = useAsyncData(() => classService.byInstructor(user.id), [user.id]);
  const classes = myClasses.data || [];

  const [selectedId, setSelectedId] = useState(null);
  const activeId = selectedId ?? classes[0]?.id ?? null;

  const { bookings, loading, error, reload } = useBookings(
    { fitness_class_id: activeId ?? undefined },
    { enabled: activeId !== null }
  );

  const classesById = useMemo(
    () => Object.fromEntries(classes.map((item) => [item.id, item])),
    [classes]
  );

  return (
    <>
      <PageHeader
        title="Teaching"
        description="The classes assigned to you and who has booked them."
      />

      <QueryState
        loading={myClasses.loading}
        error={myClasses.error}
        onRetry={myClasses.reload}
        isEmpty={classes.length === 0}
        emptyMessage="You have no classes assigned yet. An admin can assign you to one."
      >
        <div className="mb-6 flex flex-wrap gap-2">
          {classes.map((fitnessClass) => (
            <button
              key={fitnessClass.id}
              type="button"
              onClick={() => setSelectedId(fitnessClass.id)}
              className={cx(
                "rounded-full px-4 py-1.5 text-sm font-medium ring-1 ring-inset",
                fitnessClass.id === activeId
                  ? "bg-violet-600 text-white ring-violet-600"
                  : "bg-white text-slate-700 ring-slate-300 hover:bg-slate-50"
              )}
            >
              {fitnessClass.title}
            </button>
          ))}
        </div>

        <QueryState
          loading={loading}
          error={error}
          onRetry={reload}
          isEmpty={bookings.length === 0}
          emptyMessage="Nobody has booked this class yet."
        >
          <BookingsTable bookings={bookings} classesById={classesById} showStudent />
        </QueryState>
      </QueryState>
    </>
  );
}
