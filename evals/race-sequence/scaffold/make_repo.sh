#!/usr/bin/env bash
# Builds the made-up repository this case runs in.
set -euo pipefail
mkdir -p booking
cat > booking/__init__.py <<'FIGURE_EOF'

FIGURE_EOF
mkdir -p booking
cat > booking/models.py <<'FIGURE_EOF'
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Event:
    event_id: str
    name: str
    seats: tuple[str, ...]


@dataclass(frozen=True)
class Booking:
    event_id: str
    seat: str
    customer_id: str


@dataclass(frozen=True)
class Hold:
    hold_id: str
    event_id: str
    customer_id: str
    seats: tuple[str, ...]
    expires_at: datetime

    def active_at(self, now: datetime) -> bool:
        return now < self.expires_at
FIGURE_EOF
mkdir -p booking
cat > booking/store.py <<'FIGURE_EOF'
import threading
from datetime import datetime

from booking.models import Booking, Hold


class Store:
    """In-memory persistence. The real service swaps in a database-backed store with the same methods.

    Methods that claim seats check and write in one step (a transaction in the database store),
    so two customers can never claim the same seat.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._bookings: list[Booking] = []
        self._holds: dict[str, Hold] = {}

    def bookings_for(self, event_id: str) -> list[Booking]:
        return [b for b in self._bookings if b.event_id == event_id]

    def holds_for(self, event_id: str, now: datetime) -> list[Hold]:
        return [h for h in self._holds.values() if h.event_id == event_id and h.active_at(now)]

    def get_hold(self, hold_id: str) -> Hold | None:
        return self._holds.get(hold_id)

    def add_booking(self, booking: Booking, now: datetime) -> bool:
        """Adds the booking unless its seat is booked or held. Returns whether it was added."""
        with self._lock:
            if booking.seat in self._taken(booking.event_id, now):
                return False
            self._bookings.append(booking)
            return True

    def add_hold(self, hold: Hold, now: datetime) -> bool:
        """Adds the hold unless any of its seats is booked or held. Returns whether it was added."""
        with self._lock:
            if self._taken(hold.event_id, now) & set(hold.seats):
                return False
            self._holds[hold.hold_id] = hold
            return True

    def replace_hold(self, hold_id: str, bookings: list[Booking], now: datetime) -> bool:
        """Swaps an active hold for bookings. Returns False if the hold is gone or expired."""
        with self._lock:
            hold = self._holds.get(hold_id)
            if hold is None or not hold.active_at(now):
                return False
            del self._holds[hold_id]
            self._bookings.extend(bookings)
            return True

    def remove_hold(self, hold_id: str) -> None:
        self._holds.pop(hold_id, None)

    def _taken(self, event_id: str, now: datetime) -> set[str]:
        booked = {b.seat for b in self.bookings_for(event_id)}
        held = {s for h in self.holds_for(event_id, now) for s in h.seats}
        return booked | held
FIGURE_EOF
mkdir -p booking
cat > booking/service.py <<'FIGURE_EOF'
import uuid
from datetime import datetime, timedelta, timezone

from booking.models import Booking, Event, Hold
from booking.store import Store

HOLD_DURATION = timedelta(minutes=10)
MAX_HELD_SEATS = 4


class BookingError(Exception):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def book(store: Store, event: Event, seat: str, customer_id: str, now: datetime | None = None) -> Booking:
    if seat not in event.seats:
        raise BookingError(f"{seat} is not a seat at {event.name}")
    booking = Booking(event.event_id, seat, customer_id)
    if not store.add_booking(booking, now or _now()):
        raise BookingError(f"{seat} is already booked or held")
    return booking


def available_seats(store: Store, event: Event, now: datetime | None = None) -> tuple[str, ...]:
    now = now or _now()
    booked = {b.seat for b in store.bookings_for(event.event_id)}
    held = {s for h in store.holds_for(event.event_id, now) for s in h.seats}
    return tuple(s for s in event.seats if s not in booked | held)


def hold(store: Store, event: Event, seats: list[str], customer_id: str, now: datetime | None = None) -> Hold:
    now = now or _now()
    unknown = [s for s in seats if s not in event.seats]
    if unknown:
        raise BookingError(f"{', '.join(unknown)} not seats at {event.name}")
    if not seats or len(set(seats)) != len(seats):
        raise BookingError("hold one or more distinct seats")
    already_held = sum(len(h.seats) for h in store.holds_for(event.event_id, now) if h.customer_id == customer_id)
    if already_held + len(seats) > MAX_HELD_SEATS:
        raise BookingError(f"a customer can hold at most {MAX_HELD_SEATS} seats per event")
    new_hold = Hold(str(uuid.uuid4()), event.event_id, customer_id, tuple(seats), now + HOLD_DURATION)
    if not store.add_hold(new_hold, now):
        raise BookingError("one or more seats are already booked or held")
    return new_hold


def confirm_hold(store: Store, hold_id: str, customer_id: str, now: datetime | None = None) -> list[Booking]:
    now = now or _now()
    held = _own_hold(store, hold_id, customer_id)
    if held is None:
        raise BookingError("the hold has expired or was released")
    bookings = [Booking(held.event_id, s, customer_id) for s in held.seats]
    if not store.replace_hold(hold_id, bookings, now):
        raise BookingError("the hold has expired or was released")
    return bookings


def release_hold(store: Store, hold_id: str, customer_id: str) -> None:
    if _own_hold(store, hold_id, customer_id) is not None:
        store.remove_hold(hold_id)


def _own_hold(store: Store, hold_id: str, customer_id: str) -> Hold | None:
    held = store.get_hold(hold_id)
    if held is not None and held.customer_id != customer_id:
        raise BookingError("the hold belongs to another customer")
    return held
FIGURE_EOF
mkdir -p tests
cat > tests/__init__.py <<'FIGURE_EOF'

FIGURE_EOF
mkdir -p tests
cat > tests/test_service.py <<'FIGURE_EOF'
import threading
import unittest
from datetime import datetime, timedelta, timezone

from booking.models import Event
from booking.service import BookingError, available_seats, book, confirm_hold, hold, release_hold
from booking.store import Store

EVENT = Event("e1", "Quartet", ("A1", "A2", "A3"))
BIG = Event("e2", "Orchestra", ("B1", "B2", "B3", "B4", "B5", "B6"))
T0 = datetime(2026, 1, 1, 20, 0, tzinfo=timezone.utc)


class BookTest(unittest.TestCase):
    def test_books_a_free_seat(self):
        store = Store()
        book(store, EVENT, "A1", "c1")
        self.assertEqual([b.seat for b in store.bookings_for("e1")], ["A1"])

    def test_rejects_a_taken_seat(self):
        store = Store()
        book(store, EVENT, "A1", "c1")
        with self.assertRaises(BookingError):
            book(store, EVENT, "A1", "c2")



class HoldTest(unittest.TestCase):
    def setUp(self):
        self.store = Store()

    def test_held_seats_cannot_be_booked_or_held_by_others(self):
        hold(self.store, EVENT, ["A1", "A2"], "c1", now=T0)
        with self.assertRaises(BookingError):
            book(self.store, EVENT, "A1", "c2", now=T0)
        with self.assertRaises(BookingError):
            hold(self.store, EVENT, ["A2", "A3"], "c2", now=T0)
        self.assertEqual(available_seats(self.store, EVENT, now=T0), ("A3",))

    def test_booked_seats_cannot_be_held(self):
        book(self.store, EVENT, "A1", "c1", now=T0)
        with self.assertRaises(BookingError):
            hold(self.store, EVENT, ["A1"], "c2", now=T0)

    def test_hold_expires_after_ten_minutes(self):
        hold(self.store, EVENT, ["A1"], "c1", now=T0)
        just_before = T0 + timedelta(minutes=10) - timedelta(seconds=1)
        self.assertEqual(available_seats(self.store, EVENT, now=just_before), ("A2", "A3"))
        at_expiry = T0 + timedelta(minutes=10)
        self.assertEqual(available_seats(self.store, EVENT, now=at_expiry), ("A1", "A2", "A3"))
        book(self.store, EVENT, "A1", "c2", now=at_expiry)

    def test_confirm_turns_hold_into_bookings(self):
        h = hold(self.store, EVENT, ["A1", "A3"], "c1", now=T0)
        confirm_hold(self.store, h.hold_id, "c1", now=T0 + timedelta(minutes=9))
        bookings = self.store.bookings_for("e1")
        self.assertEqual(sorted((b.seat, b.customer_id) for b in bookings), [("A1", "c1"), ("A3", "c1")])
        self.assertEqual(available_seats(self.store, EVENT, now=T0 + timedelta(hours=1)), ("A2",))

    def test_cannot_confirm_an_expired_hold(self):
        h = hold(self.store, EVENT, ["A1"], "c1", now=T0)
        with self.assertRaises(BookingError):
            confirm_hold(self.store, h.hold_id, "c1", now=T0 + timedelta(minutes=10))
        self.assertEqual(self.store.bookings_for("e1"), [])

    def test_cannot_confirm_twice_or_after_release(self):
        h = hold(self.store, EVENT, ["A1"], "c1", now=T0)
        confirm_hold(self.store, h.hold_id, "c1", now=T0)
        with self.assertRaises(BookingError):
            confirm_hold(self.store, h.hold_id, "c1", now=T0)
        self.assertEqual(len(self.store.bookings_for("e1")), 1)
        h2 = hold(self.store, EVENT, ["A2"], "c1", now=T0)
        release_hold(self.store, h2.hold_id, "c1")
        with self.assertRaises(BookingError):
            confirm_hold(self.store, h2.hold_id, "c1", now=T0)

    def test_release_frees_seats_and_is_repeatable(self):
        h = hold(self.store, EVENT, ["A1"], "c1", now=T0)
        release_hold(self.store, h.hold_id, "c1")
        release_hold(self.store, h.hold_id, "c1")
        self.assertEqual(available_seats(self.store, EVENT, now=T0), ("A1", "A2", "A3"))

    def test_only_the_holder_can_confirm_or_release(self):
        h = hold(self.store, EVENT, ["A1"], "c1", now=T0)
        with self.assertRaises(BookingError):
            confirm_hold(self.store, h.hold_id, "c2", now=T0)
        with self.assertRaises(BookingError):
            release_hold(self.store, h.hold_id, "c2")
        self.assertEqual(available_seats(self.store, EVENT, now=T0), ("A2", "A3"))

    def test_at_most_four_seats_per_customer_per_event(self):
        with self.assertRaises(BookingError):
            hold(self.store, BIG, ["B1", "B2", "B3", "B4", "B5"], "c1", now=T0)
        hold(self.store, BIG, ["B1", "B2", "B3"], "c1", now=T0)
        with self.assertRaises(BookingError):
            hold(self.store, BIG, ["B4", "B5"], "c1", now=T0)
        hold(self.store, BIG, ["B4"], "c1", now=T0)
        hold(self.store, BIG, ["B5", "B6"], "c2", now=T0)

    def test_rejects_unknown_duplicate_or_empty_seats(self):
        for seats in (["Z9"], ["A1", "A1"], []):
            with self.assertRaises(BookingError):
                hold(self.store, EVENT, seats, "c1", now=T0)
        self.assertEqual(available_seats(self.store, EVENT, now=T0), EVENT.seats)

    def test_concurrent_holds_on_one_seat_admit_exactly_one(self):
        wins = []
        start = threading.Barrier(20)

        def attempt(customer):
            start.wait()
            try:
                hold(self.store, EVENT, ["A1"], customer, now=T0)
                wins.append(customer)
            except BookingError:
                pass

        threads = [threading.Thread(target=attempt, args=(f"c{i}",)) for i in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(wins), 1)


if __name__ == "__main__":
    unittest.main()
FIGURE_EOF

