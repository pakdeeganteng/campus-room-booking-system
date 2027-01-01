import json
import logging
import sys
import time
from typing import Any

import pika
from pika.exceptions import AMQPConnectionError

from app.config import get_rabbitmq_config


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)
logger = logging.getLogger("booking-event-consumer")

QUEUE_NAME = "booking_events"
DEAD_LETTER_EXCHANGE = "booking.events.dlx"
DEAD_LETTER_QUEUE = "booking_events.failed"
SUPPORTED_EVENT_TYPES = {
    "booking.created",
    "booking.updated",
    "booking.cancelled"
}


def process_booking_event(payload: Any) -> None:
    if not isinstance(payload, dict):
        raise ValueError("Event payload must be a JSON object")

    event_type = payload.get("event_type")
    event_id = payload.get("event_id")
    booking_id = payload.get("booking_id")
    user_id = payload.get("user_id")

    if event_type not in SUPPORTED_EVENT_TYPES:
        raise ValueError("Unsupported event type")
    if not event_id or not booking_id or not user_id:
        raise ValueError("Event must contain event_id, booking_id, and user_id")
    if not isinstance(payload.get("data"), dict):
        raise ValueError("Event data must be a JSON object")

    logger.info(
        "Processed booking event event_type=%s event_id=%s booking_id=%s user_id=%s",
        event_type,
        event_id,
        booking_id,
        user_id
    )


def on_message(channel, method, properties, body):
    try:
        payload = json.loads(body.decode("utf-8"))
        process_booking_event(payload)
        channel.basic_ack(delivery_tag=method.delivery_tag)
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
        logger.error(
            "Failed to process booking event error_type=%s",
            type(error).__name__,
            extra={
                "delivery_tag": method.delivery_tag
            }
        )
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
    except Exception as error:
        logger.error(
            "Unexpected booking event consumer error error_type=%s",
            type(error).__name__,
            extra={
                "delivery_tag": method.delivery_tag
            }
        )
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def run_consumer() -> None:
    rabbitmq = get_rabbitmq_config()

    while True:
        try:
            credentials = pika.PlainCredentials(
                rabbitmq["username"],
                rabbitmq["password"]
            )
            parameters = pika.ConnectionParameters(
                host=rabbitmq["host"],
                port=rabbitmq["port"],
                virtual_host=rabbitmq["virtual_host"],
                credentials=credentials,
                heartbeat=30,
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
            channel.basic_qos(prefetch_count=10)
            channel.basic_consume(
                queue=QUEUE_NAME,
                on_message_callback=on_message
            )

            logger.info("Booking event consumer started")
            channel.start_consuming()
        except AMQPConnectionError as error:
            logger.error(
                "Booking event consumer connection failed; retrying error_type=%s",
                type(error).__name__
            )
            time.sleep(5)


if __name__ == "__main__":
    try:
        run_consumer()
    except KeyboardInterrupt:
        logger.info("Booking event consumer stopped")
        sys.exit(0)
