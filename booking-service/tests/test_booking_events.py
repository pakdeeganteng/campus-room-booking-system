import json
import os
import sys
import unittest
from datetime import date, time
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.config import ConfigurationError
from app import events
from app import event_consumer
from app.routes import bookings as bookings_module


class FakeCursor:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, row=None):
        self.row = row
        self.executions = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query, params=None):
        self.executions.append((query, params))
        return FakeCursor(self.row)


class BookingEventTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.rabbitmq_env_patcher = patch.dict(
            os.environ,
            {
                "RABBITMQ_USER": "test-user",
                "RABBITMQ_PASSWORD": "test-password"
            }
        )
        self.rabbitmq_env_patcher.start()
        self.user_id = "22222222-2222-4222-8222-222222222222"
        self.booking = {
            "id": "11111111-1111-4111-8111-111111111111",
            "room_id": 1,
            "booking_date": date(2099, 1, 15),
            "start_time": time(9, 0),
            "end_time": time(11, 0),
            "purpose": "Meeting",
            "status": "pending"
        }

    def tearDown(self):
        self.rabbitmq_env_patcher.stop()

    def test_build_booking_event_created(self):
        event = events.build_booking_event(
            "booking.created",
            self.booking,
            self.user_id
        )

        self.assertEqual(event["event_type"], "booking.created")
        self.assertEqual(event["booking_id"], self.booking["id"])
        self.assertEqual(event["user_id"], self.user_id)
        self.assertIn("event_id", event)
        self.assertIn("timestamp", event)
        self.assertEqual(event["data"]["booking_date"], "2099-01-15")

    @patch("app.events.pika.BlockingConnection")
    def test_publish_booking_event_success(self, connection_mock):
        channel = Mock()
        channel.basic_publish.return_value = None
        channel.exchange_declare.return_value = None
        channel.confirm_delivery.return_value = None
        connection = connection_mock.return_value
        connection.channel.return_value = channel
        connection.is_open = True

        with self.assertLogs("booking-events", level="INFO") as logs:
            result = events.publish_booking_event(
                "booking.created",
                self.booking,
                self.user_id
            )

        self.assertTrue(result)
        published_event = json.loads(
            channel.basic_publish.call_args.kwargs["body"]
        )
        self.assertIn(
            f"event_type={published_event['event_type']}",
            logs.output[0]
        )
        self.assertIn(
            f"event_id={published_event['event_id']}",
            logs.output[0]
        )
        self.assertIn(
            f"booking_id={published_event['booking_id']}",
            logs.output[0]
        )
        channel.exchange_declare.assert_any_call(
            exchange="booking.events",
            exchange_type="topic",
            durable=True
        )
        channel.basic_publish.assert_called_once()

    @patch("app.events.pika.BlockingConnection")
    def test_publisher_close_failure_does_not_change_success(self, connection_mock):
        channel = Mock()
        connection = connection_mock.return_value
        connection.channel.return_value = channel
        connection.is_open = True
        connection.close.side_effect = RuntimeError("close failed")

        result = events.publish_booking_event(
            "booking.created",
            self.booking,
            self.user_id
        )

        self.assertTrue(result)

    @patch("app.events.pika.BlockingConnection")
    def test_publish_booking_event_connection_failure(self, connection_mock):
        connection_mock.side_effect = events.AMQPConnectionError(
            "sensitive connection detail"
        )

        with self.assertLogs("booking-events", level="ERROR") as logs:
            result = events.publish_booking_event(
                "booking.updated",
                self.booking,
                self.user_id
            )

        self.assertFalse(result)
        self.assertNotIn("sensitive connection detail", "\n".join(logs.output))

    @patch("app.events.pika.BlockingConnection")
    def test_publisher_requires_rabbitmq_credentials(self, connection_mock):
        with patch.dict(
            os.environ,
            {"RABBITMQ_USER": "", "RABBITMQ_PASSWORD": ""}
        ):
            with self.assertLogs("booking-events", level="ERROR") as logs:
                result = events.publish_booking_event(
                    "booking.created",
                    self.booking,
                    self.user_id
                )

        self.assertFalse(result)
        connection_mock.assert_not_called()
        self.assertNotIn("test-password", "\n".join(logs.output))

    def test_consumer_processes_supported_event(self):
        event_consumer.process_booking_event({
            "event_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "booking.created",
            "booking_id": self.booking["id"],
            "user_id": self.user_id,
            "data": self.booking
        })

    def test_consumer_logs_identity_for_each_supported_event(self):
        event_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        supported_types = (
            "booking.created",
            "booking.updated",
            "booking.cancelled"
        )

        for event_type in supported_types:
            with self.subTest(event_type=event_type):
                payload = {
                    "event_id": event_id,
                    "event_type": event_type,
                    "booking_id": self.booking["id"],
                    "user_id": self.user_id,
                    "data": self.booking
                }

                with self.assertLogs("booking-event-consumer", level="INFO") as logs:
                    event_consumer.process_booking_event(payload)

                log_line = "\n".join(logs.output)
                self.assertIn(f"event_type={event_type}", log_line)
                self.assertIn(f"event_id={event_id}", log_line)
                self.assertIn(
                    f"booking_id={self.booking['id']}",
                    log_line
                )

    def test_consumer_rejects_invalid_event(self):
        with self.assertRaises(ValueError):
            event_consumer.process_booking_event({
                "event_type": "unsupported.event",
                "data": {}
            })

    def test_consumer_acknowledges_valid_message(self):
        channel = Mock()
        method = Mock(delivery_tag=12)
        body = json.dumps({
            "event_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "booking.cancelled",
            "booking_id": self.booking["id"],
            "user_id": self.user_id,
            "data": {
                "id": self.booking["id"],
                "room_id": 1,
                "booking_date": "2099-01-15",
                "start_time": "09:00",
                "end_time": "11:00",
                "purpose": "Meeting",
                "status": "pending"
            }
        }).encode("utf-8")

        event_consumer.on_message(channel, method, Mock(), body)

        channel.basic_ack.assert_called_once_with(delivery_tag=12)
        channel.basic_nack.assert_not_called()

    def test_consumer_nacks_invalid_message(self):
        channel = Mock()
        method = Mock(delivery_tag=13)

        event_consumer.on_message(
            channel,
            method,
            Mock(),
            b"{invalid-json"
        )

        channel.basic_nack.assert_called_once_with(
            delivery_tag=13,
            requeue=False
        )
        channel.basic_ack.assert_not_called()

    def test_consumer_requires_rabbitmq_credentials(self):
        with patch.dict(
            os.environ,
            {"RABBITMQ_USER": "", "RABBITMQ_PASSWORD": ""}
        ):
            with patch.object(event_consumer.pika, "BlockingConnection") as connect:
                with self.assertRaises(ConfigurationError):
                    event_consumer.run_consumer()

        connect.assert_not_called()

    def test_consumer_does_not_log_unexpected_exception_text(self):
        channel = Mock()
        method = Mock(delivery_tag=14)
        body = json.dumps({
            "event_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "booking.created",
            "booking_id": self.booking["id"],
            "user_id": self.user_id,
            "data": {
                **self.booking,
                "booking_date": "2099-01-15",
                "start_time": "09:00",
                "end_time": "11:00"
            }
        }).encode("utf-8")

        with patch.object(
            event_consumer,
            "process_booking_event",
            side_effect=RuntimeError("sensitive consumer detail")
        ):
            with self.assertLogs(
                "booking-event-consumer",
                level="ERROR"
            ) as logs:
                event_consumer.on_message(channel, method, Mock(), body)

        self.assertNotIn(
            "sensitive consumer detail",
            "\n".join(logs.output)
        )
        channel.basic_nack.assert_called_once_with(
            delivery_tag=14,
            requeue=False
        )

    def test_create_booking_publishes_created_event(self):
        connection = FakeConnection(row=self.booking)

        with self.app.test_request_context(
            "/api/bookings",
            method="POST",
            json={
                "room_id": 1,
                "booking_date": "2099-01-15",
                "start_time": "09:00",
                "end_time": "11:00",
                "purpose": "Meeting"
            }
        ):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "has_booking_conflict", return_value=False), \
                 patch.object(bookings_module, "get_connection", return_value=connection), \
                 patch.object(bookings_module, "publish_booking_event") as publisher:
                response, status = bookings_module.create_booking()

        self.assertEqual(status, 201)
        publisher.assert_called_once()
        self.assertEqual(publisher.call_args.args[0], "booking.created")

    def test_create_booking_succeeds_when_publisher_returns_false(self):
        connection = FakeConnection(row=self.booking)

        with self.app.test_request_context(
            "/api/bookings",
            method="POST",
            json={
                "room_id": 1,
                "booking_date": "2099-01-15",
                "start_time": "09:00",
                "end_time": "11:00",
                "purpose": "Meeting"
            }
        ):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "has_booking_conflict", return_value=False), \
                 patch.object(bookings_module, "get_connection", return_value=connection), \
                 patch.object(bookings_module, "publish_booking_event", return_value=False):
                response, status = bookings_module.create_booking()

        self.assertEqual(status, 201)

    def test_conflicted_create_does_not_publish_event(self):
        with self.app.test_request_context(
            "/api/bookings",
            method="POST",
            json={
                "room_id": 1,
                "booking_date": "2099-01-15",
                "start_time": "09:00",
                "end_time": "11:00",
                "purpose": "Meeting"
            }
        ):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "has_booking_conflict", return_value=True), \
                 patch.object(bookings_module, "get_connection", return_value=FakeConnection()), \
                 patch.object(bookings_module, "publish_booking_event") as publisher:
                response, status = bookings_module.create_booking()

        self.assertEqual(status, 409)
        publisher.assert_not_called()

    def test_update_booking_publishes_updated_event(self):
        existing = dict(self.booking)
        returned = dict(existing)
        returned["purpose"] = "Updated meeting"
        connection = FakeConnection(row=returned)

        with self.app.test_request_context(
            "/api/bookings/11111111-1111-4111-8111-111111111111",
            method="PATCH",
            json={"purpose": "Updated meeting"}
        ):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "get_booking", return_value=existing), \
                 patch.object(bookings_module, "validate_room", return_value=(1, None)), \
                 patch.object(bookings_module, "has_booking_conflict", return_value=False), \
                 patch.object(bookings_module, "get_connection", return_value=connection), \
                 patch.object(bookings_module, "publish_booking_event") as publisher:
                response, status = bookings_module.update_booking(
                    "11111111-1111-4111-8111-111111111111"
                )

        self.assertEqual(status, 200)
        publisher.assert_called_once()
        self.assertEqual(publisher.call_args.args[0], "booking.updated")

    def test_cancel_booking_publishes_cancelled_event(self):
        existing = dict(self.booking)
        returned = dict(existing)
        returned["status"] = "cancelled"
        connection = FakeConnection(row=returned)

        with self.app.test_request_context(
            "/api/bookings/11111111-1111-4111-8111-111111111111",
            method="DELETE"
        ):
            with patch.object(bookings_module, "get_user_id", return_value=self.user_id), \
                 patch.object(bookings_module, "get_booking", return_value=existing), \
                 patch.object(bookings_module, "get_connection", return_value=connection), \
                 patch.object(bookings_module, "publish_booking_event") as publisher:
                response, status = bookings_module.cancel_booking(
                    "11111111-1111-4111-8111-111111111111"
                )

        self.assertEqual(status, 200)
        publisher.assert_called_once()
        self.assertEqual(publisher.call_args.args[0], "booking.cancelled")


if __name__ == "__main__":
    unittest.main()
