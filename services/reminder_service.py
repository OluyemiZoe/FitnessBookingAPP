from datetime import timedelta

import clock
from services.schedule import session_start


class ReminderService:
    """Emails members shortly before a class they are booked into."""

    def __init__(self, booking_repository, class_repository, user_repository, notifier, hours_ahead: int = 24):
        self.booking_repository = booking_repository
        self.class_repository = class_repository
        self.user_repository = user_repository
        self.notifier = notifier
        self.hours_ahead = hours_ahead

    def send_due(self) -> int:
        """Send every reminder that is due now. Safe to run often: each
        booking is only ever reminded once."""

        now = clock.now()
        horizon = now + timedelta(hours=self.hours_ahead)
        sent = 0

        for booking in self.booking_repository.find_reminder_candidates(now.date(), horizon.date()):
            fitness_class = self.class_repository.find_by_id(booking.fitness_class_id)

            # Without a start time there is no sensible moment to remind.
            if fitness_class is None or fitness_class.start_time is None:
                continue

            start = session_start(fitness_class, booking.booking_date)

            if not now < start <= horizon:
                continue

            student = self.user_repository.find_by_id(booking.student_id)

            if student is None:
                continue

            self.notifier.reminder(student, fitness_class, booking)
            booking.reminder_sent_at = now
            self.booking_repository.save(booking, commit=False)
            sent += 1

        if sent:
            self.booking_repository.commit()

        return sent
