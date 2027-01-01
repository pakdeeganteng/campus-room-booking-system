# RabbitMQ Event Communication

## RabbitMQ Infrastructure

Docker Compose menjalankan RabbitMQ dengan:

- AMQP port: `5672`
- Management UI: `http://localhost:15672`
- Exchange: `booking.events`
- Queue: `booking_events`
- Dead-letter exchange: `booking.events.dlx`
- Failed queue: `booking_events.failed`

Data RabbitMQ disimpan pada volume `rabbitmq_data`; volume database
autentikasi dan booking tidak diubah.

## Jalankan RabbitMQ

```bash
docker compose --env-file api-gateway/.env --env-file booking-service/.env up -d rabbitmq
```

Compose memerlukan nilai credential dari file `.env` lokal. Jika belum ada,
buat file itu dari template `.env.example` secara manual dan isi nilai lokal;
jangan menimpa file yang sudah ada atau commit file `.env`. Tetapkan
`RABBITMQ_USER` dan `RABBITMQ_PASSWORD` di Booking Service, serta gunakan nilai
yang sama saat menghubungkan Booking Service ke broker.

Periksa health check dan management UI menggunakan environment yang telah
dikonfigurasi. Jangan menulis credential riil ke dokumentasi atau source.

## Jalankan Consumer

Jalankan Booking Service di terminal tersendiri:

```powershell
cd booking-service
.\.venv\Scripts\python.exe run.py
```

Jalankan Consumer di terminal lain:

```bash
cd booking-service
.\.venv\Scripts\python.exe -m app.event_consumer
```

Consumer menerima routing key `booking.#`. Untuk payload valid, Consumer
memeriksa event type dan field identitas, mencatat log, lalu melakukan ACK.
Saat ini Consumer tidak menjalankan aksi domain lanjutan selain validasi dan
logging. Payload gagal di-NACK tanpa requeue agar masuk dead-letter queue.

## Payload Event

Semua event menggunakan struktur berikut:

```json
{
  "event_id": "uuid",
  "event_type": "booking.created",
  "timestamp": "2026-12-30T10:00:00+00:00",
  "booking_id": "uuid",
  "user_id": "uuid",
  "data": {
    "id": "uuid",
    "room_id": 1,
    "booking_date": "2027-01-15",
    "start_time": "09:00",
    "end_time": "11:00",
    "purpose": "Meeting",
    "status": "pending"
  }
}
```

Event type yang tersedia:

- `booking.created`
- `booking.updated`
- `booking.cancelled`

## Identitas dan Status Verifikasi

Publisher mencatat `event_type`, `event_id`, dan `booking_id` setelah broker
mengonfirmasi publish. Consumer mencatat identitas yang sama saat payload
valid diproses. Cocokkan ketiga nilai tersebut pada log kedua proses untuk
membuktikan penerimaan event; HTTP response saja tidak cukup.

Pengujian live yang mencocokkan log Publisher dan Consumer **belum dilakukan**.
Unit test tidak membuktikan koneksi broker atau pemrosesan end-to-end.

## Tingkah Laku Kegagalan

- Penerbit memerlukan koneksi RabbitMQ dan mengirim pesan durable.
- Penerbit tidak mengubah atau membatalkan booking yang sudah tersimpan.
- Consumer gagal memvalidasi payload dikirim ke dead-letter exchange.
- CREATE, UPDATE, dan CANCEL tetap melakukan pemeriksaan database sendiri.
- Karena belum ada transactional outbox, event dapat terlewat jika publish
  gagal setelah perubahan database berhasil disimpan.

## Pengujian

Unit test (jalankan dari direktori `booking-service`):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Untuk integrasi nyata, pastikan API Gateway, Room Service, Booking Service,
RabbitMQ, dan Consumer siap. Cek availability, lalu minta persetujuan sebelum
setiap POST, PATCH, dan DELETE. Setelah setiap mutasi, rekonsiliasi melalui
`GET /api/bookings`; jangan retry request yang gagal atau timeout dan jangan
membuat booking pengganti jika hasilnya tidak pasti.

Publisher mencatat:

```text
Booking event published event_type=<type> event_id=<uuid> booking_id=<uuid>
```

Consumer mencatat:

```text
Processed booking event event_type=<type> event_id=<uuid> booking_id=<uuid> user_id=<uuid>
```

Anggap event terbukti diterima hanya jika log Publisher dan Consumer
menunjukkan `event_type` yang sama, `event_id` yang sama, serta `booking_id`
yang sama. HTTP response saja bukan bukti pengiriman atau pemrosesan event.
