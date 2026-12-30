import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.routes import bookings as bookings_module


class FakeConnection:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False


class BookingAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.user_id = "22222222-2222-4222-8222-222222222222"
        self.valid_query = (
            "/api/bookings/availability"
            "?room_id=1"
            "&booking_date=2099-01-15"
            "&start_time=09:00"
            "&end_time=11:00"
        )

    def call_availability(self, query=None, conflict=False, user_id=None):
        target_query = query if query is not None else self.valid_query

        with self.app.test_request_context(target_query, method="GET"):
            with patch.object(
                bookings_module,
                "get_user_id",
                return_value=self.user_id if user_id is None else user_id
            ), patch.object(
                bookings_module,
                "validate_room",
                return_value=(1, None)
            ), patch.object(
                bookings_module,
                "get_connection",
                return_value=FakeConnection()
            ), patch.object(
                bookings_module,
                "has_booking_conflict",
                return_value=conflict
            ):
                return bookings_module.booking_availability()

    def test_schedule_available(self):
        response, status = self.call_availability(conflict=False)

        self.assertEqual(status, 200)
        self.assertTrue(response.get_json()["available"])

    def test_schedule_conflicted(self):
        response, status = self.call_availability(conflict=True)

        self.assertEqual(status, 200)
        self.assertFalse(response.get_json()["available"])

    def test_invalid_room_id(self):
        query = self.valid_query.replace("room_id=1", "room_id=2.5")

        with self.app.test_request_context(query, method="GET"):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id):
                response, status = bookings_module.booking_availability()

        self.assertEqual(status, 400)
        self.assertFalse(response.get_json()["success"])

    def test_invalid_date_format(self):
        response, status = self.call_availability(
            self.valid_query.replace("booking_date=2099-01-15", "booking_date=2099/01/15")
        )

        self.assertEqual(status, 400)

    def test_past_date_rejected(self):
        response, status = self.call_availability(
            self.valid_query.replace("booking_date=2099-01-15", "booking_date=2020-01-15")
        )

        self.assertEqual(status, 400)

    def test_invalid_time_format(self):
        response, status = self.call_availability(
            self.valid_query.replace("start_time=09:00", "start_time=9:00")
        )

        self.assertEqual(status, 400)

    def test_start_time_must_be_before_end_time(self):
        response, status = self.call_availability(
            self.valid_query.replace("start_time=09:00", "start_time=11:00")
        )

        self.assertEqual(status, 400)

    def test_exclude_booking_parameter_not_sent(self):
        with self.app.test_request_context(self.valid_query, method="GET"):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "get_connection", return_value=FakeConnection()), \
                 patch.object(bookings_module, "has_booking_conflict", return_value=False):
                response, status = bookings_module.booking_availability()

        self.assertEqual(status, 200)
        self.assertTrue(response.get_json()["available"])

    def test_exclude_booking_parameter_empty(self):
        query = self.valid_query + "&exclude_booking_id="

        with self.app.test_request_context(query, method="GET"):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)):
                response, status = bookings_module.booking_availability()

        self.assertEqual(status, 400)

    def test_exclude_booking_parameter_whitespace(self):
        query = self.valid_query + "&exclude_booking_id=%20%20%20"

        with self.app.test_request_context(query, method="GET"):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)):
                response, status = bookings_module.booking_availability()

        self.assertEqual(status, 400)

    def test_exclude_booking_uuid_invalid(self):
        query = self.valid_query + "&exclude_booking_id=not-a-uuid"

        with self.app.test_request_context(query, method="GET"):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)):
                response, status = bookings_module.booking_availability()

        self.assertEqual(status, 400)

    def test_exclude_booking_owned_by_user(self):
        query = self.valid_query + "&exclude_booking_id=11111111-1111-4111-8111-111111111111"

        with self.app.test_request_context(query, method="GET"):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "get_booking", return_value={"id": "11111111-1111-4111-8111-111111111111"}), \
                 patch.object(bookings_module, "get_connection", return_value=FakeConnection()), \
                 patch.object(bookings_module, "has_booking_conflict", return_value=False):
                response, status = bookings_module.booking_availability()

        self.assertEqual(status, 200)
        self.assertTrue(response.get_json()["available"])

    def test_exclude_booking_owned_by_another_user(self):
        query = self.valid_query + "&exclude_booking_id=11111111-1111-4111-8111-111111111111"

        with self.app.test_request_context(query, method="GET"):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "get_booking", return_value=None):
                response, status = bookings_module.booking_availability()

        self.assertEqual(status, 404)

    def test_authentication_failure(self):
        with self.app.test_request_context(self.valid_query, method="GET"):
            with patch.object(bookings_module, "get_user_id", return_value=None):
                response, status = bookings_module.booking_availability()

        self.assertEqual(status, 401)


if __name__ == "__main__":
    unittest.main()
