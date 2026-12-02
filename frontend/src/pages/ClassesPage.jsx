import { useState } from "react";
import { useNavigate } from "react-router-dom";

import BookClassModal from "../components/classes/BookClassModal";
import ClassCard from "../components/classes/ClassCard";
import PageHeader from "../components/layout/PageHeader";
import Button from "../components/ui/Button";
import QueryState from "../components/ui/QueryState";
import { useAuth } from "../hooks/useAuth";
import { useClasses } from "../hooks/useClasses";
import { useInstructors } from "../hooks/useInstructors";
import { useNextAvailability } from "../hooks/useNextAvailability";
import { ROLES } from "../utils/constants";

export default function ClassesPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const { classes, loading, error, reload } = useClasses();
  const { byId: instructorsById } = useInstructors();
  const { byClassId: availabilityById } = useNextAvailability();

  // null = closed; otherwise the class to pre-select ("" = let them choose)
  const [booking, setBooking] = useState(null);

  const isStudent = user?.role === ROLES.STUDENT;

  function actionFor(fitnessClass) {
    if (!user) {
      return {
        label: "Log in to book",
        variant: "secondary",
        onClick: () => navigate("/login", { state: { from: { pathname: "/classes" } } })
      };
    }

    if (isStudent) {
      return { label: "Book this class", onClick: () => setBooking(fitnessClass.id) };
    }

    return null;
  }

  return (
    <>
      <PageHeader
        title="Classes"
        description="Browse our classes and request a seat on the day you want."
        actions={
          isStudent && classes.length > 0 ? (
            <Button onClick={() => setBooking("")}>Book a class</Button>
          ) : null
        }
      />

      <QueryState
        loading={loading}
        error={error}
        onRetry={reload}
        isEmpty={classes.length === 0}
        emptyMessage="No classes have been scheduled yet."
      >
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {classes.map((fitnessClass) => (
            <ClassCard
              key={fitnessClass.id}
              fitnessClass={fitnessClass}
              instructorName={instructorsById[fitnessClass.instructor_id]?.name}
              availability={availabilityById[fitnessClass.id]}
              action={actionFor(fitnessClass)}
            />
          ))}
        </div>
      </QueryState>

      {booking !== null && (
        <BookClassModal
          classes={classes}
          instructorsById={instructorsById}
          initialClassId={booking}
          onClose={() => setBooking(null)}
          onBooked={() => {
            setBooking(null);
            navigate("/my-bookings");
          }}
        />
      )}
    </>
  );
}
