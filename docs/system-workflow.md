
# System Workflow
## Campus Room Booking System

### 1. User Authentication
1. Pengguna membuka aplikasi.
2. Pengguna memasukkan email dan password.
3. Frontend mengirim permintaan login ke API Gateway.
4. Authentication Module memvalidasi akun menggunakan Auth Database (PostgreSQL).
5. Jika berhasil, sistem memberikan JWT kepada pengguna.
6. JWT digunakan untuk mengakses endpoint yang dilindungi.
7. API Gateway memvalidasi JWT dan memeriksa role pengguna.

### 2. Room Availability
1. Pengguna memilih tanggal reservasi.
2. Pengguna menentukan waktu mulai dan selesai.
3. Frontend mengirim permintaan ketersediaan ruangan melalui API Gateway.
4. API Gateway meneruskan permintaan ke Booking Service.
5. Booking Service mengambil informasi ruangan dari Room Service melalui REST API.
6. Booking Service memeriksa jadwal reservasi aktif pada Booking Database (PostgreSQL).
7. Sistem memeriksa kapasitas dan bentrok jadwal.
8. Booking Service mengembalikan daftar ruangan yang tersedia kepada frontend melalui API Gateway.

### 3. Create Booking
1. Pengguna memilih ruangan.
2. Pengguna memasukkan jumlah peserta.
3. Pengguna mengirim permintaan reservasi.
4. API Gateway memvalidasi JWT dan hak akses pengguna.
5. Booking Service memeriksa keberadaan ruangan melalui Room Service.
6. Booking Service memvalidasi jumlah peserta dan kapasitas ruangan.
7. Booking Service memeriksa bentrok jadwal reservasi.
8. Pemeriksaan dan penyimpanan reservasi dilakukan secara aman menggunakan transaksi database untuk mencegah pemesanan ganda.
9. Jika seluruh validasi berhasil, reservasi disimpan ke Booking Database.
10. Booking Service menerbitkan event booking.confirmed melalui RabbitMQ.

### 4. Cancel Booking
1. Pengguna membuka riwayat reservasi.
2. Pengguna memilih reservasi yang ingin dibatalkan.
3. Pengguna mengirim permintaan pembatalan.
4. Booking Service memvalidasi kepemilikan reservasi.
5. Booking Service memeriksa status reservasi.
6. Jika pembatalan valid, status reservasi berubah menjadi cancelled.
7. Perubahan disimpan ke Booking Database.
8. Booking Service menerbitkan event booking.cancelled melalui RabbitMQ.
9. Jadwal pada rentang waktu reservasi tersebut kembali tersedia.

### 5. Administrator
1. Administrator login melalui aplikasi.
2. API Gateway memvalidasi JWT dan role administrator.
3. Administrator membuka halaman pengelolaan ruangan.
4. Administrator dapat menambahkan ruangan.
5. Administrator dapat mengubah informasi ruangan.
6. Administrator dapat menghapus ruangan sesuai aturan sistem.
7. Data ruangan dikelola oleh Room Service dan disimpan di Room Database (MySQL).

### 6. Error Handling
Sistem menerapkan beberapa mekanisme untuk menangani kegagalan:
- Request Timeout: membatasi waktu tunggu komunikasi antarservice.
- Retry: mengulangi permintaan tertentu ketika terjadi kegagalan sementara.
- Circuit Breaker: menghentikan sementara permintaan ke service yang mengalami gangguan.
- Structured Logging: mencatat aktivitas dan kesalahan sistem secara terstruktur.

Tujuannya menjaga stabilitas sistem ketika terjadi kegagalan komunikasi antarservice.

### 7. Asynchronous Communication
1. Booking Service menerbitkan event ketika reservasi berhasil dibuat atau dibatalkan.
2. RabbitMQ menerima dan menyimpan pesan dalam antrean.
3. Event Consumer menerima dan memproses pesan.
4. Sistem mencatat hasil pemrosesan event melalui Structured Logging.

Event yang digunakan:
- booking.confirmed
- booking.cancelled
