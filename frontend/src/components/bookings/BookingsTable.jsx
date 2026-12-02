import { formatDate } from "../../utils/format";
import { Table, Td } from "../ui/Table";
import StatusBadge from "./StatusBadge";

/**
 * A list of bookings. `classesById` / `usersById` turn ids into names;
 * `renderActions(booking)` fills the last column (omit for a read-only table).
 */
export default function BookingsTable({
  bookings,
  classesById = {},
  usersById = {},
  showStudent = false,
  renderActions
}) {
  const headers = ["Class", "Date"];

  if (showStudent) headers.push("Student");

  headers.push("Status");

  if (renderActions) headers.push("");

  return (
    <Table headers={headers}>
      {bookings.map((booking) => {
        const student = usersById[booking.student_id];

        return (
          <tr key={booking.id}>
            <Td className="font-medium text-slate-900">
              {classesById[booking.fitness_class_id]?.title ?? `Class #${booking.fitness_class_id}`}
            </Td>
            <Td>{formatDate(booking.booking_date)}</Td>
            {showStudent && (
              <Td>{student ? student.name : `Student #${booking.student_id}`}</Td>
            )}
            <Td>
              <StatusBadge status={booking.status} />
            </Td>
            {renderActions && <Td className="text-right">{renderActions(booking)}</Td>}
          </tr>
        );
      })}
    </Table>
  );
}
