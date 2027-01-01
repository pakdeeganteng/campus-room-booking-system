import os
import re
import uuid
from datetime import date, datetime, time
from typing import Any, Optional, cast

import requests
from flask import Blueprint, jsonify, request

from app.db import get_connection
from app.events import publish_booking_event

bookings_bp = Blueprint("bookings", __name__)

ROOM_SERVICE_URL = os.getenv(
    "ROOM_SERVICE_URL",
    "http://127.0.0.1:8001"
)


def serialize_booking(booking: Any) -> Optional[dict[str, Any]]:
    if booking is None:
        return None

    return {
        key: value.isoformat()
        if isinstance(value, (date, datetime, time))
        else value
        for key, value in booking.items()
    }


def get_user_id() -> Optional[str]:
    user_id = request.headers.get("X-User-Id")

    if not user_id:
        return None

    try:
        return str(uuid.UUID(user_id))
    except (ValueError, TypeError, AttributeError):
        return None


def validate_room(room_id: Any) -> tuple[Optional[int], Optional[str]]:
    try:
        if isinstance(room_id, bool):
            return None, "Room ID tidak valid"

        if isinstance(room_id, int):
            normalized_room_id = room_id
        elif isinstance(room_id, str):
            import re

            stripped_room_id = room_id.strip()

            if not re.fullmatch(r"[0-9]+", stripped_room_id):
                return None, "Room ID harus berupa angka"

            normalized_room_id = int(stripped_room_id)
        else:
            return None, "Room ID harus berupa angka"

        if normalized_room_id <= 0:
            return None, "Room ID harus berupa angka positif"

        response = requests.get(
            f"{ROOM_SERVICE_URL}/api/rooms/{normalized_room_id}",
            timeout=5
        )

        if response.status_code == 404:
            return None, "Ruangan tidak ditemukan"

        response.raise_for_status()
        result = response.json()
        room = result.get("data")

        if not room:
            return None, "Data ruangan tidak valid"

        if not room.get("status"):
            return None, "Ruangan sedang tidak aktif"

        return normalized_room_id, None

    except ValueError:
        return None, "Room ID harus berupa angka"
    except requests.RequestException:
        return None, "Room Service tidak dapat dihubungi"
    except (AttributeError, TypeError):
        return None, "Respons Room Service tidak valid"


def validate_booking_data(
    data: Any,
    partial: bool = False
) -> tuple[Optional[dict[str, Any]], Optional[str]]:
    import re

    allowed_fields = {
        "room_id",
        "booking_date",
        "start_time",
        "end_time",
        "purpose"
    }

    if not isinstance(data, dict):
        return None, "Format request harus berupa JSON object"

    unknown_fields = set(data.keys()) - allowed_fields

    if unknown_fields:
        return None, "Terdapat field yang tidak diperbolehkan"

    if not partial:
        missing = [
            field for field in allowed_fields
            if field not in data
        ]

        if missing:
            return None, f"Field wajib belum diisi: {', '.join(sorted(missing))}"

    result = {}

    try:
        for field in ("room_id", "booking_date", "start_time", "end_time", "purpose"):
            if field not in data:
                continue

            value = data[field]

            if field == "room_id":
                if isinstance(value, bool):
                    raise ValueError("Room ID tidak valid")

                if isinstance(value, int):
                    room_id = value
                elif isinstance(value, str) and re.fullmatch(r"[0-9]+", value.strip()):
                    room_id = int(value.strip())
                else:
                    raise ValueError("Room ID harus berupa angka bulat")

                if room_id <= 0:
                    raise ValueError("Room ID harus positif")

                result[field] = room_id

            elif field == "booking_date":
                if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                    raise ValueError("Format tanggal tidak valid")

                result[field] = date.fromisoformat(value)

            elif field in ("start_time", "end_time"):
                if not isinstance(value, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", value):
                    raise ValueError("Format waktu tidak valid")

                result[field] = time.fromisoformat(value)

            elif field == "purpose":
                if not isinstance(value, str) or not value.strip():
                    raise ValueError("Purpose wajib diisi")

                if len(value.strip()) > 255:
                    raise ValueError("Purpose maksimal 255 karakter")

                result[field] = value.strip()

        return result, None

    except (ValueError, TypeError, OverflowError):
        return None, "Format data tidak valid. Gunakan tanggal YYYY-MM-DD, waktu HH:MM, dan Room ID angka bulat."



def get_booking(booking_id: str, user_id: str) -> Optional[dict[str, Any]]:
    with get_connection() as conn:
        booking = conn.execute(
            """
            SELECT *
            FROM bookings
            WHERE id = %s AND user_id = %s
            """,
            (booking_id, user_id)
        ).fetchone()
        return cast(Optional[dict[str, Any]], booking)




def has_booking_conflict(
    conn,
    room_id: int,
    booking_date: date,
    start_time: time,
    end_time: time,
    exclude_booking_id: Optional[str] = None
) -> bool:
    lock_key = f"booking:{room_id}:{booking_date.isoformat()}"

    conn.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
        (lock_key,)
    )

    query = """
        SELECT EXISTS (
            SELECT 1
            FROM bookings
            WHERE room_id = %s
              AND booking_date = %s
              AND status IN ('pending', 'confirmed')
              AND start_time < %s
              AND end_time > %s
    """

    params = [
        room_id,
        booking_date,
        end_time,
        start_time
    ]

    if exclude_booking_id:
        query += " AND id != %s"
        params.append(exclude_booking_id)

    query += ") AS has_conflict"

    result = conn.execute(query, params).fetchone()

    return bool(result["has_conflict"])


@bookings_bp.get("/availability")
def booking_availability():
    user_id = get_user_id()

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Identitas pengguna tidak valid"
        }), 401

    room_id_value = request.args.get("room_id")
    booking_date_value = request.args.get("booking_date")
    start_time_value = request.args.get("start_time")
    end_time_value = request.args.get("end_time")
    exclude_booking_id = request.args.get("exclude_booking_id")

    missing = [
        field
        for field, value in (
            ("room_id", room_id_value),
            ("booking_date", booking_date_value),
            ("start_time", start_time_value),
            ("end_time", end_time_value)
        )
        if value is None or value.strip() == ""
    ]

    if missing:
        return jsonify({
            "success": False,
            "message": f"Field wajib belum diisi: {', '.join(missing)}"
        }), 400

    room_id, error = validate_room(room_id_value)

    if error:
        return jsonify({"success": False, "message": error}), 400

    room_id = cast(int, room_id)

    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", cast(str, booking_date_value)):
            raise ValueError

        booking_date = date.fromisoformat(cast(str, booking_date_value))
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Format tanggal tidak valid"
        }), 400

    if booking_date < date.today():
        return jsonify({
            "success": False,
            "message": "Tanggal booking tidak boleh di masa lalu"
        }), 400

    try:
        if (
            not re.fullmatch(r"[0-9]{2}:[0-9]{2}", cast(str, start_time_value))
            or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", cast(str, end_time_value))
        ):
            raise ValueError

        start_time = time.fromisoformat(cast(str, start_time_value))
        end_time = time.fromisoformat(cast(str, end_time_value))
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Format waktu tidak valid"
        }), 400

    if start_time >= end_time:
        return jsonify({
            "success": False,
            "message": "Waktu mulai harus lebih awal dari waktu selesai"
        }), 400

    normalized_exclude_booking_id: Optional[str] = None

    if "exclude_booking_id" in request.args:
        if exclude_booking_id is None or exclude_booking_id.strip() == "":
            return jsonify({
                "success": False,
                "message": "Exclude booking ID tidak boleh kosong"
            }), 400

        try:
            normalized_exclude_booking_id = str(uuid.UUID(exclude_booking_id.strip()))
        except (ValueError, TypeError, AttributeError):
            return jsonify({
                "success": False,
                "message": "Exclude booking ID tidak valid"
            }), 400

        excluded_booking = get_booking(normalized_exclude_booking_id, user_id)

        if not excluded_booking:
            return jsonify({
                "success": False,
                "message": "Booking tidak ditemukan atau bukan milik pengguna"
            }), 404

    with get_connection() as conn:
        conflict = has_booking_conflict(
            conn,
            room_id,
            booking_date,
            start_time,
            end_time,
            exclude_booking_id=normalized_exclude_booking_id
        )

    return jsonify({
        "success": True,
        "available": not conflict
    }), 200


@bookings_bp.get("")
def list_bookings():
    user_id = get_user_id()

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Identitas pengguna tidak valid"
        }), 401

    with get_connection() as conn:
        bookings = conn.execute(
            """
            SELECT *
            FROM bookings
            WHERE user_id = %s
            ORDER BY booking_date DESC, start_time DESC
            """,
            (user_id,)
        ).fetchall()

    return jsonify({
        "success": True,
        "data": [serialize_booking(item) for item in bookings]
    }), 200


@bookings_bp.post("")
def create_booking():
    user_id = get_user_id()

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Identitas pengguna tidak valid"
        }), 401

    data, error = validate_booking_data(request.get_json(silent=True))

    if error:
        return jsonify({"success": False, "message": error}), 400
    data = cast(dict[str, Any], data)

    booking_date = cast(date, data["booking_date"])
    start_time = cast(time, data["start_time"])
    end_time = cast(time, data["end_time"])

    if booking_date < date.today():
        return jsonify({
            "success": False,
            "message": "Tanggal booking tidak boleh di masa lalu"
        }), 400

    if start_time >= end_time:
        return jsonify({
            "success": False,
            "message": "Waktu mulai harus lebih awal dari waktu selesai"
        }), 400

    room_id, error = validate_room(data["room_id"])

    if error:
        return jsonify({"success": False, "message": error}), 400
    room_id = cast(int, room_id)

    with get_connection() as conn:
        conflict = has_booking_conflict(
            conn,
            room_id,
            booking_date,
            start_time,
            end_time
        )

        if conflict:
            return jsonify({
                "success": False,
                "message": "Jadwal ruangan sudah dipesan pada waktu tersebut"
            }), 409

        booking = conn.execute(
            """
            INSERT INTO bookings (
                user_id,
                room_id,
                booking_date,
                start_time,
                end_time,
                purpose
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                user_id,
                room_id,
                booking_date,
                start_time,
                end_time,
                data["purpose"]
            )
        ).fetchone()
        booking = cast(Optional[dict[str, Any]], booking)

    if booking:
        publish_booking_event("booking.created", booking, user_id)

    return jsonify({
        "success": True,
        "message": "Booking berhasil dibuat",
        "data": serialize_booking(booking)
    }), 201


@bookings_bp.get("/<booking_id>")
def show_booking(booking_id):
    user_id = get_user_id()

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Identitas pengguna tidak valid"
        }), 401

    try:
        booking_id = str(uuid.UUID(booking_id))
    except ValueError:
        return jsonify({
            "success": False,
            "message": "Booking ID tidak valid"
        }), 400

    booking = get_booking(booking_id, user_id)

    if not booking:
        return jsonify({
            "success": False,
            "message": "Booking tidak ditemukan"
        }), 404

    return jsonify({
        "success": True,
        "data": serialize_booking(booking)
    }), 200


@bookings_bp.patch("/<booking_id>")
def update_booking(booking_id):
    user_id = get_user_id()

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Identitas pengguna tidak valid"
        }), 401

    try:
        booking_id = str(uuid.UUID(booking_id))
    except ValueError:
        return jsonify({
            "success": False,
            "message": "Booking ID tidak valid"
        }), 400

    existing = get_booking(booking_id, user_id)

    if not existing:
        return jsonify({
            "success": False,
            "message": "Booking tidak ditemukan"
        }), 404

    if existing["status"] != "pending":
        return jsonify({
            "success": False,
            "message": "Hanya booking pending yang dapat diubah"
        }), 409

    data, error = validate_booking_data(
        request.get_json(silent=True),
        partial=True
    )

    if error:
        return jsonify({"success": False, "message": error}), 400
    data = cast(dict[str, Any], data)

    updated = {
        "room_id": data.get("room_id", existing["room_id"]),
        "booking_date": data.get("booking_date", existing["booking_date"]),
        "start_time": data.get("start_time", existing["start_time"]),
        "end_time": data.get("end_time", existing["end_time"]),
        "purpose": data.get("purpose", existing["purpose"])
    }
    booking_date = cast(date, updated["booking_date"])
    start_time = cast(time, updated["start_time"])
    end_time = cast(time, updated["end_time"])

    if booking_date < date.today():
        return jsonify({
            "success": False,
            "message": "Tanggal booking tidak boleh di masa lalu"
        }), 400

    if start_time >= end_time:
        return jsonify({
            "success": False,
            "message": "Waktu mulai harus lebih awal dari waktu selesai"
        }), 400

    room_id, error = validate_room(updated["room_id"])

    if error:
        return jsonify({"success": False, "message": error}), 400
    room_id = cast(int, room_id)

    with get_connection() as conn:
        conflict = has_booking_conflict(
            conn,
            room_id,
            booking_date,
            start_time,
            end_time,
            exclude_booking_id=booking_id
        )

        if conflict:
            return jsonify({
                "success": False,
                "message": "Jadwal ruangan sudah dipesan pada waktu tersebut"
            }), 409

        booking = conn.execute(
            """
            UPDATE bookings
            SET room_id = %s,
                booking_date = %s,
                start_time = %s,
                end_time = %s,
                purpose = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s AND user_id = %s
              AND status = 'pending'
            RETURNING *
            """,
            (
                room_id,
                updated["booking_date"],
                updated["start_time"],
                updated["end_time"],
                updated["purpose"],
                booking_id,
                user_id
            )
        ).fetchone()
        booking = cast(Optional[dict[str, Any]], booking)

    if not booking:
        return jsonify({
            "success": False,
            "message": "Booking tidak ditemukan atau status booking sudah berubah"
        }), 409

    publish_booking_event("booking.updated", booking, user_id)

    return jsonify({
        "success": True,
        "message": "Booking berhasil diperbarui",
        "data": serialize_booking(booking)
    }), 200


@bookings_bp.delete("/<booking_id>")
def cancel_booking(booking_id):
    user_id = get_user_id()

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Identitas pengguna tidak valid"
        }), 401

    try:
        booking_id = str(uuid.UUID(booking_id))
    except ValueError:
        return jsonify({
            "success": False,
            "message": "Booking ID tidak valid"
        }), 400

    existing = get_booking(booking_id, user_id)

    if not existing:
        return jsonify({
            "success": False,
            "message": "Booking tidak ditemukan"
        }), 404

    if existing["status"] not in ("pending", "confirmed"):
        return jsonify({
            "success": False,
            "message": "Booking ini tidak dapat dibatalkan"
        }), 409

    with get_connection() as conn:
        booking = conn.execute(
            """
            UPDATE bookings
            SET status = 'cancelled',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s AND user_id = %s
              AND status IN ('pending', 'confirmed')
            RETURNING *
            """,
            (booking_id, user_id)
        ).fetchone()
        booking = cast(Optional[dict[str, Any]], booking)

    if not booking:
        return jsonify({
            "success": False,
            "message": "Booking tidak ditemukan atau status booking sudah berubah"
        }), 409

    publish_booking_event("booking.cancelled", booking, user_id)

    return jsonify({
        "success": True,
        "message": "Booking berhasil dibatalkan",
        "data": serialize_booking(booking)
    }), 200
