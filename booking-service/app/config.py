import os
from typing import TypedDict

from dotenv import load_dotenv


load_dotenv()


class ConfigurationError(RuntimeError):
    pass


class RabbitMQConfig(TypedDict):
    host: str
    port: int
    username: str
    password: str
    virtual_host: str
    exchange: str


def required_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or not value.strip():
        raise ConfigurationError(f"{name} must be set")
    return value


def get_port(name: str, default: int) -> int:
    raw_port = os.getenv(name, str(default))
    try:
        port = int(raw_port)
    except ValueError:
        raise ConfigurationError(f"{name} must be a valid TCP port") from None

    if not 1 <= port <= 65535:
        raise ConfigurationError(f"{name} must be a valid TCP port")
    return port


def get_rabbitmq_config() -> RabbitMQConfig:
    return {
        "host": os.getenv("RABBITMQ_HOST", "127.0.0.1"),
        "port": get_port("RABBITMQ_PORT", 5672),
        "username": required_env("RABBITMQ_USER"),
        "password": required_env("RABBITMQ_PASSWORD"),
        "virtual_host": os.getenv("RABBITMQ_VHOST", "/"),
        "exchange": os.getenv("RABBITMQ_EXCHANGE", "booking.events"),
    }
