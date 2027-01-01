
# Campus Room Booking System

## 1. Deskripsi Sistem

Campus Room Booking System merupakan aplikasi reservasi ruangan
kampus yang digunakan untuk mendukung kegiatan akademik dan
nonakademik.

Pengguna dapat melihat ketersediaan ruangan, melakukan reservasi,
melihat riwayat, dan membatalkan reservasi.

Administrator dapat mengelola informasi ruangan dan kapasitasnya.

## 2. Tujuan Sistem

1. Mempermudah proses reservasi ruangan kampus.
2. Menampilkan informasi ketersediaan ruangan.
3. Mencegah jadwal reservasi yang bertabrakan.
4. Memastikan jumlah peserta tidak melebihi kapasitas.
5. Memisahkan layanan menggunakan Microservices Architecture.

## 3. Technology Stack

| Komponen | Teknologi |
|---|---|
| Frontend | React.js |
| API Gateway | Node.js + Express |
| Authentication | JWT |
| Room Service | PHP + Laravel |
| Booking Service | Python + Flask |
| Room Database | MySQL |
| Booking Database | PostgreSQL |
| Message Broker | RabbitMQ |
| Containerization | Docker Compose |
| API Documentation | Swagger / OpenAPI |

## 4. Microservices

### 4.1 Room Service

Bertanggung jawab mengelola:
- Data ruangan.
- Nama ruangan.
- Kapasitas.
- Status ruangan.
- Informasi ruangan.

Database: MySQL.

### 4.2 Booking Service

Bertanggung jawab mengelola:
- Reservasi ruangan.
- Validasi jadwal.
- Validasi kapasitas.
- Riwayat reservasi.
- Pembatalan reservasi.

Database: PostgreSQL.

### 4.3 API Gateway

Bertanggung jawab mengelola:
- Pintu masuk seluruh request frontend.
- Routing ke masing-masing service.
- Validasi JWT.
- Otorisasi berdasarkan role.

Teknologi: Node.js dan Express.

### 4.4 RabbitMQ Event Communication

Booking Service menerbitkan event ke exchange topic durabel
`booking.events` setelah operasi database berhasil.

Event yang digunakan:
- `booking.created`
- `booking.updated`
- `booking.cancelled`

Event Consumer menerima routing key `booking.#`, memproses payload,
dan mengirim pesan gagal ke `booking.events.dlx`. Penerbitan event gagal
tidak membatalkan transaksi booking yang sudah berhasil disimpan.

Publisher mencatat `event_type`, `event_id`, dan `booking_id` setelah publish
terkonfirmasi. Consumer memvalidasi jenis dan struktur event, mencatat tiga
identitas tersebut, lalu melakukan ACK. Consumer saat ini tidak menjalankan
aksi domain lanjutan selain validasi dan logging. Pengujian live yang
mencocokkan identitas pada log Publisher dan Consumer belum dilakukan.

### 4.5 Authentication

Menangani:
- Registrasi pengguna.
- Login.
- Pembuatan JWT.
- Identitas dan hak akses pengguna.

## 5. Komunikasi Antarservice

### Synchronous Communication

Menggunakan REST API untuk komunikasi antara
Booking Service dan Room Service.

### Asynchronous Communication

Menggunakan RabbitMQ dengan event:
- `booking.created`
- `booking.updated`
- `booking.cancelled`

## 6. Resilience Pattern

Sistem akan menerapkan:
- Timeout.
- Retry.
- Circuit Breaker.

## 7. Logging

Menggunakan structured logging untuk mencatat:
- Request API.
- Aktivitas pengguna.
- Aktivitas antarservice.
- Kesalahan sistem.
- Event asynchronous.

## 8. Deployment

Seluruh komponen akan dijalankan menggunakan
Docker Compose.
