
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

Sistem menggunakan Microservices Architecture dengan pemisahan tanggung jawab:

1. API Gateway sebagai pintu masuk permintaan frontend.
2. Authentication Module menangani autentikasi pengguna.
3. Room Service mengelola informasi ruangan.
4. Booking Service mengelola reservasi.
5. RabbitMQ menangani komunikasi asynchronous.
6. Setiap service mengelola database masing-masing.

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
│
├── docs/
│   ├── architecture.md
│   ├── architecture-diagram.md
│   ├── api-endpoints.md
│   └── system-workflow.md
│
└── README.md
```

Struktur ini merupakan struktur awal dan akan dikembangkan sesuai kebutuhan implementasi.

## 8. Resilience Pattern

Sistem direncanakan menerapkan:

- Timeout: membatasi waktu tunggu komunikasi.
- Retry: mencoba kembali permintaan yang gagal secara aman.
- Circuit Breaker: menghentikan sementara permintaan ke service yang mengalami kegagalan.

## 9. Asynchronous Communication

RabbitMQ digunakan sebagai message broker.

Event yang direncanakan:

- `booking.confirmed`
- `booking.cancelled`

Event akan diproses oleh Event Consumer.

## 10. Konfigurasi dan Menjalankan Aplikasi

Panduan konfigurasi environment, Docker Compose, dan cara menjalankan aplikasi akan ditambahkan setelah seluruh service selesai dikembangkan.

File konfigurasi contoh akan disediakan melalui `.env.example`.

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

**Status:** Tahap persiapan dokumentasi dan perancangan sistem.

Proyek dikembangkan secara bertahap. Setiap service akan diuji sebelum melanjutkan ke tahap berikutnya.
