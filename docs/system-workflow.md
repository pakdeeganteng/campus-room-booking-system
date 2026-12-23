
# System Workflow
## Campus Room Booking System

### 1. User Authentication
1. Pengguna membuka aplikasi.
2. Pengguna memasukkan email dan password.
3. Frontend mengirim permintaan login ke API Gateway.
4. Authentication Service memvalidasi akun.
5. Sistem memberikan JWT jika login berhasil.
6. JWT digunakan untuk mengakses endpoint yang dilindungi.

### 2. Room Availability
1. Pengguna memilih tanggal reservasi.
2. Pengguna menentukan waktu mulai dan selesai.
3. Frontend meminta ketersediaan ruangan.
4. Booking Service berkomunikasi dengan Room Service.
5. Room Service memberikan informasi ruangan.
6. Sistem menampilkan ruangan yang tersedia.

### 3. Create Booking
1. Pengguna memilih ruangan.
2. Pengguna memasukkan jumlah peserta.
3. Pengguna mengirim permintaan reservasi.
4. Booking Service memvalidasi data.
5. Sistem memeriksa kapasitas ruangan.
6. Sistem memeriksa bentrok jadwal.
7. Jika valid, reservasi disimpan.
8. Sistem menerbitkan event booking.confirmed.
9. RabbitMQ menerima event tersebut.

### 4. Cancel Booking
1. Pengguna membuka riwayat reservasi.
2. Pengguna memilih reservasi.
3. Pengguna melakukan pembatalan.
4. Booking Service memvalidasi kepemilikan reservasi.
5. Status reservasi berubah menjadi cancelled.
6. Sistem menerbitkan event booking.cancelled.
7. Jadwal kembali tersedia.

### 5. Administrator
1. Administrator login.
2. Administrator membuka pengelolaan ruangan.
3. Administrator dapat menambah ruangan.
4. Administrator dapat mengubah informasi ruangan.
5. Administrator dapat menghapus ruangan sesuai aturan sistem.

### 6. Error Handling
Sistem menerapkan:
- Request Timeout
- Retry
- Circuit Breaker
- Structured Logging

Tujuannya menjaga sistem tetap stabil ketika terjadi kegagalan komunikasi antarservice.
