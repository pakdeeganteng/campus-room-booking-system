import os
import sys
import unittest
from datetime import date, time
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.routes import bookings as bookings_module


class FakeResponse:
    status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return {
            "success": True,
            "data": {
                "id": 1,
                "status": True
            }
        }


class FakeCursor:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, update_row=None):
        self.update_row = update_row
        self.executions = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query, params=None):
        self.executions.append((query, params))
        return FakeCursor(self.update_row)


class BookingHardeningTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.publisher_patcher = patch.object(
            bookings_module,
            "publish_booking_event",
            return_value=True
        )
        self.publisher_patcher.start()

    def tearDown(self):
        self.publisher_patcher.stop()

    @patch("app.routes.bookings.requests.get")
    def test_validate_room_accepts_positive_integer(self, get_mock):
        get_mock.return_value = FakeResponse()
        self.assertEqual(bookings_module.validate_room(1), (1, None))

    @patch("app.routes.bookings.requests.get")
    def test_validate_room_accepts_numeric_string(self, get_mock):
        get_mock.return_value = FakeResponse()
        self.assertEqual(bookings_module.validate_room(" 12 "), (12, None))

    def test_validate_room_rejects_boolean(self):
        self.assertIsNone(bookings_module.validate_room(True)[0])
        self.assertIsNone(bookings_module.validate_room(False)[0])

    def test_validate_room_rejects_decimal(self):
        self.assertIsNone(bookings_module.validate_room(2.5)[0])

    def test_validate_room_rejects_non_positive_integer(self):
        self.assertIsNone(bookings_module.validate_room(0)[0])
        self.assertIsNone(bookings_module.validate_room(-1)[0])

    def test_validate_room_rejects_decimal_string(self):
        self.assertIsNone(bookings_module.validate_room("2.5")[0])

    def test_update_pending_booking_contains_pending_status_in_sql(self):
        existing = {
            "id": "11111111-1111-4111-8111-111111111111",
            "user_id": "22222222-2222-4222-8222-222222222222",
            "room_id": 1,
            "booking_date": date.today(),
            "start_time": time(9, 0),
            "end_time": time(10, 0),
            "purpose": "Meeting",
            "status": "pending"
        }
        returned = dict(existing)
        returned["purpose"] = "Updated meeting"
        connection = FakeConnection(update_row=returned)

        with self.app.test_request_context(
            "/api/bookings/11111111-1111-4111-8111-111111111111",
            method="PATCH",
            json={"purpose": "Updated meeting"}
        ):
            with patch.object(bookings_module, "get_user_id", return_value=existing["user_id"]), \
                 patch.object(bookings_module, "get_booking", return_value=existing), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "has_booking_conflict", return_value=False), \
                 patch.object(bookings_module, "get_connection", return_value=connection):
                response, status = bookings_module.update_booking(
                    "11111111-1111-4111-8111-111111111111"
                )

        self.assertEqual(status, 200)
        update_execution = next(
            execution for execution in connection.executions
            if "UPDATE bookings" in execution[0]
        )
        self.assertIn("AND status = 'pending'", update_execution[0])

    def test_update_cancelled_booking_is_rejected(self):
        existing = {
            "id": "11111111-1111-4111-8111-111111111111",
            "user_id": "22222222-2222-4222-8222-222222222222",
            "room_id": 1,
            "booking_date": date.today(),
            "start_time": time(9, 0),
            "end_time": time(10, 0),
            "purpose": "Meeting",
            "status": "cancelled"
        }

        with self.app.test_request_context(
            "/api/bookings/11111111-1111-4111-8111-111111111111",
            method="PATCH",
            json={"purpose": "Updated meeting"}
        ):
            with patch.object(bookings_module, "get_user_id", return_value=existing["user_id"]), \
                 patch.object(bookings_module, "get_booking", return_value=existing):
                response, status = bookings_module.update_booking(
                    "11111111-1111-4111-8111-111111111111"
                )

        self.assertEqual(status, 409)

    def test_cancel_pending_and_confirmed_bookings_contains_allowed_statuses(self):
        for booking_status in ("pending", "confirmed"):
            existing = {
                "id": "11111111-1111-4111-8111-111111111111",
                "user_id": "22222222-2222-4222-8222-222222222222",
                "room_id": 1,
                "booking_date": date.today(),
                "start_time": time(9, 0),
                "end_time": time(10, 0),
                "purpose": "Meeting",
                "status": booking_status
            }
            returned = dict(existing)
            returned["status"] = "cancelled"
            connection = FakeConnection(update_row=returned)

            with self.app.test_request_context(
                "/api/bookings/11111111-1111-4111-8111-111111111111",
                method="DELETE"
            ):
                with patch.object(bookings_module, "get_user_id", return_value=existing["user_id"]), \
                     patch.object(bookings_module, "get_booking", return_value=existing), \
                     patch.object(bookings_module, "get_connection", return_value=connection):
                    response, status = bookings_module.cancel_booking(
                        "11111111-1111-4111-8111-111111111111"
                    )

            self.assertEqual(status, 200)
            update_execution = next(
                execution for execution in connection.executions
                if "UPDATE bookings" in execution[0]
            )
            self.assertIn("AND status IN ('pending', 'confirmed')", update_execution[0])

    def test_cancel_cancelled_booking_is_rejected(self):
        existing = {
            "id": "11111111-1111-4111-8111-111111111111",
            "user_id": "22222222-2222-4222-8222-222222222222",
            "status": "cancelled"
        }

        with self.app.test_request_context(
            "/api/bookings/11111111-1111-4111-8111-111111111111",
            method="DELETE"
        ):
            with patch.object(bookings_module, "get_user_id", return_value=existing["user_id"]), \
                 patch.object(bookings_module, "get_booking", return_value=existing):
                response, status = bookings_module.cancel_booking(
                    "11111111-1111-4111-8111-111111111111"
                )

        self.assertEqual(status, 409)

    def test_update_returns_conflict_when_status_changes_before_update(self):
        existing = {
            "id": "11111111-1111-4111-8111-111111111111",
            "user_id": "22222222-2222-4222-8222-222222222222",
            "room_id": 1,
            "booking_date": date.today(),
            "start_time": time(9, 0),
            "end_time": time(10, 0),
            "purpose": "Meeting",
            "status": "pending"
        }
        connection = FakeConnection(update_row=None)

        with self.app.test_request_context(
            "/api/bookings/11111111-1111-4111-8111-111111111111",
            method="PATCH",
            json={"purpose": "Updated meeting"}
        ):
            with patch.object(bookings_module, "get_user_id", return_value=existing["user_id"]), \
                 patch.object(bookings_module, "get_booking", return_value=existing), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "has_booking_conflict", return_value=False), \
                 patch.object(bookings_module, "get_connection", return_value=connection):
                response, status = bookings_module.update_booking(
                    "11111111-1111-4111-8111-111111111111"
                )

        self.assertEqual(status, 409)

    def test_cancel_returns_conflict_when_status_changes_before_update(self):
        existing = {
            "id": "11111111-1111-4111-8111-111111111111",
            "user_id": "22222222-2222-4222-8222-222222222222",
            "status": "confirmed"
        }
        connection = FakeConnection(update_row=None)

        with self.app.test_request_context(
            "/api/bookings/11111111-1111-4111-8111-111111111111",
            method="DELETE"
        ):
            with patch.object(bookings_module, "get_user_id", return_value=existing["user_id"]), \
                 patch.object(bookings_module, "get_booking", return_value=existing), \
                 patch.object(bookings_module, "get_connection", return_value=connection):
                response, status = bookings_module.cancel_booking(
                    "11111111-1111-4111-8111-111111111111"
                )

        self.assertEqual(status, 409)

    def test_booking_owned_by_another_user_is_not_found(self):
        with self.app.test_request_context(
            "/api/bookings/11111111-1111-4111-8111-111111111111",
            method="DELETE"
        ):
            with patch.object(bookings_module, "get_user_id", return_value="22222222-2222-4222-8222-222222222222"), \
                 patch.object(bookings_module, "get_booking", return_value=None):
                response, status = bookings_module.cancel_booking(
                    "11111111-1111-4111-8111-111111111111"
                )

        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
