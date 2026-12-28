CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS bookings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    room_id BIGINT NOT NULL,
    booking_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    purpose VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'confirmed', 'cancelled', 'rejected')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT bookings_valid_time
        CHECK (start_time < end_time),

    CONSTRAINT bookings_valid_purpose
        CHECK (LENGTH(TRIM(purpose)) > 0)
);

CREATE INDEX IF NOT EXISTS idx_bookings_user_id
ON bookings (user_id);

CREATE INDEX IF NOT EXISTS idx_bookings_room_date
ON bookings (room_id, booking_date);

CREATE INDEX IF NOT EXISTS idx_bookings_status
ON bookings (status);
