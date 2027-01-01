import json
import logging
import uuid
from datetime import date, datetime, time, timezone
from typing import Any, Optional

import pika
from pika.exceptions import AMQPConnectionError

from app.config import ConfigurationError, get_rabbitmq_config


logger = logging.getLogger("booking-events")

QUEUE_NAME = "booking_events"
DEAD_LETTER_EXCHANGE = "booking.events.dlx"
DEAD_LETTER_QUEUE = "booking_events.failed"


def serialize_event_value(value: Any) -> Any:
    if isinstance(value, (date, datetime, time)):
        return value.isoformat()
    return value


def build_booking_event(
    event_type: str,
    booking: dict[str, Any],
    user_id: str
) -> dict[str, Any]:
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "booking_id": str(booking["id"]),
        "user_id": str(user_id),
        "data": {
            key: serialize_event_value(value)
            for key, value in booking.items()
        }
    }


def publish_booking_event(
    event_type: str,
    booking: dict[str, Any],
    user_id: str
) -> bool:
    event = build_booking_event(event_type, booking, user_id)
    connection: Optional[pika.BlockingConnection] = None

    try:
        rabbitmq = get_rabbitmq_config()
        credentials = pika.PlainCredentials(
            rabbitmq["username"],
            rabbitmq["password"]
        )
        parameters = pika.ConnectionParameters(
            host=rabbitmq["host"],
            port=rabbitmq["port"],
            virtual_host=rabbitmq["virtual_host"],
            credentials=credentials,
            connection_attempts=3,
            retry_delay=1,
            socket_timeout=5,
            blocked_connection_timeout=5
        )
        connection = pika.BlockingConnection(parameters)
        channel = connection.channel()
        channel.exchange_declare(
            exchange=rabbitmq["exchange"],
            exchange_type="topic",
            durable=True
        )
        channel.exchange_declare(
            exchange=DEAD_LETTER_EXCHANGE,
            exchange_type="topic",
            durable=True
        )
        channel.queue_declare(queue=DEAD_LETTER_QUEUE, durable=True)
        channel.queue_bind(
            queue=DEAD_LETTER_QUEUE,
            exchange=DEAD_LETTER_EXCHANGE,
            routing_key="#"
        )
        channel.queue_declare(
            queue=QUEUE_NAME,
            durable=True,
            arguments={"x-dead-letter-exchange": DEAD_LETTER_EXCHANGE}
        )
        channel.queue_bind(
            queue=QUEUE_NAME,
            exchange=rabbitmq["exchange"],
            routing_key="booking.#"
        )
        channel.confirm_delivery()

        routing_key = event_type
        channel.basic_publish(
            exchange=rabbitmq["exchange"],
            routing_key=routing_key,
            body=json.dumps(event, separators=(",", ":")),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,
                message_id=event["event_id"],
                type=event_type
            ),
            mandatory=True
        )

        logger.info(
            "Booking event published event_type=%s event_id=%s booking_id=%s",
            event_type,
            event["event_id"],
            event["booking_id"]
        )
        return True
    except ConfigurationError as error:
        logger.error(
            "Booking event publish configuration invalid event_type=%s event_id=%s booking_id=%s reason=%s",
            event_type,
            event["event_id"],
            event["booking_id"],
            error
        )
        return False
    except (AMQPConnectionError, pika.exceptions.AMQPChannelError) as error:
        logger.error(
            "Failed to publish booking event event_type=%s event_id=%s booking_id=%s error_type=%s",
            event_type,
            event["event_id"],
            event["booking_id"],
            type(error).__name__
        )
        return False
    except Exception as error:
        logger.error(
            "Unexpected booking event publisher error event_type=%s event_id=%s booking_id=%s error_type=%s",
            event_type,
            event["event_id"],
            event["booking_id"],
            type(error).__name__
        )
        return False
    finally:
        if connection is not None and connection.is_open:
            try:
                connection.close()
            except Exception as error:
                logger.warning(
                    "Failed to close RabbitMQ publisher connection error_type=%s",
                    type(error).__name__
                )
