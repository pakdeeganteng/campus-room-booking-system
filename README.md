
# Campus Room Booking System

## 1. Deskripsi Proyek

Campus Room Booking System merupakan aplikasi reservasi ruangan kampus untuk mendukung kegiatan akademik dan nonakademik.

Sistem ini memungkinkan pengguna melihat ketersediaan ruangan, melakukan reservasi, melihat riwayat pemesanan, serta membatalkan reservasi.

Administrator memiliki hak akses untuk mengelola informasi ruangan dan kapasitasnya.

Proyek ini dikembangkan sebagai tugas Ujian Akhir Semester (UAS) dengan pendekatan Microservices Architecture.

## 2. Tujuan Sistem

1. Mempermudah proses reservasi ruangan kampus.
2. Menampilkan informasi ketersediaan ruangan.
3. Mencegah jadwal reservasi bertabrakan.
4. Memastikan jumlah peserta sesuai kapasitas.
5. Menerapkan arsitektur microservices.

## 3. Fitur Utama

### Pengguna
- Registrasi dan login.
- Melihat daftar ruangan.
- Memeriksa ketersediaan berdasarkan tanggal dan waktu.
- Melakukan reservasi.
- Melihat status dan riwayat reservasi.
- Membatalkan reservasi sendiri.

### Administrator
- Login administrator.
- Menambahkan ruangan.
- Mengubah informasi ruangan.
- Menghapus ruangan sesuai aturan sistem.

### Sistem
- Validasi kapasitas ruangan.
- Pencegahan bentrok jadwal.
- Autentikasi dan otorisasi JWT.
- Komunikasi REST API.
- Asynchronous messaging menggunakan RabbitMQ.
- Resilience pattern.
- Structured logging.

## 4. Technology Stack

| Komponen | Teknologi |
|---|---|
| Frontend | React.js |
| API Gateway | Node.js + Express |
| Room Service | PHP + Laravel |
| Booking Service | Python + Flask |
| Authentication | JWT |
| Room Database | MySQL |
| Booking Database | PostgreSQL |
| Auth Database | PostgreSQL |
| Message Broker | RabbitMQ |
| Containerization | Docker Compose |
| API Testing | Postman / Swagger UI |
| Version Control | Git + GitHub |

Catatan: Teknologi di atas merupakan stack yang direncanakan untuk implementasi proyek.


## 5. Arsitektur Sistem

Sistem menggunakan Microservices Architecture dengan pemisahan tanggung jawab sebagai berikut:

1. React Frontend sebagai antarmuka pengguna.
2. API Gateway menggunakan Node.js dan Express sebagai satu-satunya pintu masuk permintaan frontend.
3. Authentication Module berada di dalam API Gateway untuk menangani registrasi, login, validasi JWT, dan hak akses pengguna.
4. Auth Database menggunakan PostgreSQL untuk menyimpan data akun pengguna.
5. Room Service menggunakan PHP dan Laravel untuk mengelola data ruangan dengan MySQL.
6. Booking Service menggunakan Python dan Flask untuk mengelola reservasi dengan PostgreSQL.
7. RabbitMQ digunakan untuk komunikasi asynchronous antarservice.
8. Event Consumer memproses event reservasi.
9. Setiap service memiliki tanggung jawab dan pengelolaan database masing-masing.

Diagram arsitektur tersedia di:

`docs/architecture-diagram.md`

Penjelasan arsitektur tersedia di:

`docs/architecture.md`

## 6. Dokumentasi

| Dokumen | Lokasi |
|---|---|
| Architecture Documentation | docs/architecture.md |
| Architecture Diagram | docs/architecture-diagram.md |
| API Endpoints | docs/api-endpoints.md |
| System Workflow | docs/system-workflow.md |


## 7. Struktur Repository

```text
campus-room-booking-system/
|-- docs/
|   |-- architecture.md
|   |-- architecture-diagram.md
|   |-- api-endpoints.md
|   `-- system-workflow.md
|-- frontend/
|   |-- src/
|   `-- package.json
`-- README.md
```

## 8. Resilience Pattern

Sistem direncanakan menerapkan:

- Timeout: membatasi waktu tunggu komunikasi.
- Retry: mencoba kembali permintaan yang gagal secara aman.
- Circuit Breaker: menghentikan sementara permintaan ke service yang mengalami kegagalan.

## 9. Asynchronous Communication

RabbitMQ digunakan sebagai message broker.

Event yang dipublikasikan:

- `booking.created`
- `booking.updated`
- `booking.cancelled`

Event akan diproses oleh Event Consumer.

### Day 7 — RabbitMQ

RabbitMQ dapat dijalankan melalui Docker Compose:

```bash
docker compose --env-file api-gateway/.env --env-file booking-service/.env up -d rabbitmq
```

Jika file `.env` lokal belum tersedia, salin file `.env.example` yang sesuai
secara manual dan isi nilai lokal sebelum menjalankan Compose. Jangan menimpa
file `.env` yang sudah ada atau memasukkannya ke source control. Isi `AUTH_DB_*`
di `api-gateway/.env`, serta `DB_*` dan `RABBITMQ_*` di `booking-service/.env`.
Jangan gunakan nilai kosong atau default untuk credential. `JWT_SECRET` harus
berupa nilai acak minimal 32 byte.

Management UI tersedia pada `http://localhost:15672`.

Jalankan Booking Service pada terminal tersendiri:

```powershell
cd booking-service
.\.venv\Scripts\python.exe run.py
```

Consumer booking dapat dijalankan dengan:

```bash
cd booking-service
.\.venv\Scripts\python.exe -m app.event_consumer
```

Jalankan unit test Booking Service dari direktori `booking-service`:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Pengujian end-to-end event memerlukan booking uji yang disetujui. Periksa
availability terlebih dahulu dan cocokkan log Publisher dengan Consumer;
jangan mengulang mutasi yang gagal atau timeout. Langkah lengkap dan format
bukti ada di `docs/rabbitmq.md`. Pengujian live yang mencocokkan log Publisher
dan Consumer belum dilakukan. Diagram arsitektur dan urutan event tersedia di
`docs/architecture-diagram.md` dan `docs/system-workflow.md`.

## 10. Konfigurasi dan Menjalankan Aplikasi

Konfigurasikan setiap service menggunakan file contoh environment secara lokal. Jangan memasukkan password, JWT, atau secret ke source control.

Jalankan service backend dan API Gateway sesuai konfigurasi lokal sebelum membuka frontend.

Dokumentasi Swagger UI tersedia pada API Gateway setelah gateway dijalankan:

- Swagger UI: `http://localhost:8080/api/docs`
- OpenAPI JSON: `http://localhost:8080/api/openapi.json`

### Jalankan React Frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite akan menampilkan URL lokal, biasanya `http://localhost:5173`. Frontend
menggunakan API Gateway di `http://127.0.0.1:8080` secara default. Jika alamat
berbeda, atur `VITE_API_BASE_URL` pada environment lokal frontend.

## 11. Pengujian

Pengujian yang akan dilakukan:

1. Pengujian autentikasi pengguna.
2. Pengujian hak akses administrator.
3. Pengujian ketersediaan ruangan.
4. Pengujian reservasi berhasil.
5. Pengujian bentrok jadwal.
6. Pengujian kapasitas ruangan.
7. Pengujian pembatalan reservasi.
8. Pengujian asynchronous event.
9. Pengujian kegagalan salah satu service.
10. End-to-end testing.

Hasil pengujian akan didokumentasikan setelah implementasi selesai.

## 12. Status Pengembangan

**Status:** Pengembangan bertahap.

- Day 1: Dokumentasi dan perancangan arsitektur.
- Day 2: API Gateway dan Authentication menggunakan Node.js, Express, PostgreSQL, dan JWT.
- Day 3: Room Service menggunakan Laravel dan MySQL serta integrasi API Gateway.
- Day 4: Booking Service dan pencegahan bentrok jadwal.
- Day 5: Hardening booking dan endpoint availability.
- Day 6: OpenAPI dan Swagger UI pada API Gateway.
- Day 7: RabbitMQ publisher dan event consumer.
- Day 8: React frontend untuk autentikasi dan alur booking pengguna.

Proyek dikembangkan secara bertahap. Setiap service akan diuji sebelum melanjutkan ke tahap berikutnya.
