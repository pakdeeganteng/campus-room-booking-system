
# API Endpoints Documentation

## 1. Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/auth/register | Registrasi pengguna |
| POST | /api/auth/login | Login pengguna |
| GET | /api/auth/me | Informasi pengguna login |
| POST | /api/auth/logout | Logout pengguna |

## 2. Room Service

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/rooms | Menampilkan daftar ruangan |
| GET | /api/rooms/:id | Detail ruangan |
| POST | /api/rooms | Menambahkan ruangan |
| PUT | /api/rooms/:id | Memperbarui ruangan |
| DELETE | /api/rooms/:id | Menghapus ruangan |

## 3. Booking Service

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/bookings | Membuat reservasi |
| GET | /api/bookings | Melihat riwayat reservasi |
| GET | /api/bookings/:id | Detail reservasi |
| GET | /api/bookings/availability?room_id=1&booking_date=YYYY-MM-DD&start_time=HH:MM&end_time=HH:MM&exclude_booking_id=UUID | Memeriksa ketersediaan jadwal ruangan |
| PATCH | /api/bookings/:id | Memperbarui booking pending |
| DELETE | /api/bookings/:id | Membatalkan booking pending atau confirmed |

## 4. Authorization

- Pengguna hanya dapat melihat dan mengelola reservasi miliknya.
- Administrator dapat mengelola data ruangan.
- Endpoint yang dilindungi membutuhkan JWT.
- Hak akses diperiksa berdasarkan role pengguna.

## 5. Booking Validation

Sebelum reservasi dikonfirmasi, sistem melakukan:

1. Memeriksa keberadaan ruangan.
2. Memeriksa jumlah peserta.
3. Memvalidasi kapasitas ruangan.
4. Memeriksa bentrok jadwal.
5. Menyimpan reservasi jika seluruh validasi berhasil.

## 6. Asynchronous Events

| Event | Description |
|---|---|
| booking.created | Booking berhasil disimpan |
| booking.updated | Booking berhasil diperbarui |
| booking.cancelled | Booking berhasil dibatalkan (status diubah menjadi cancelled) |

Detail routing key, queue, dan payload tersedia di `docs/rabbitmq.md`.

## 7. API Documentation

Dokumentasi interaktif tersedia melalui Swagger UI:

`http://localhost:8080/api/docs`

Spesifikasi OpenAPI JSON:

`http://localhost:8080/api/openapi.json`
