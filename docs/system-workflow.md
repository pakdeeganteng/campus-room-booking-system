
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
7. Booking Service memeriksa bentrok jadwal.
8. Booking Service mengembalikan nilai `available` kepada frontend melalui API Gateway. Hasil ini tidak mengunci jadwal.

### 3. Create Booking
1. Pengguna memilih ruangan.
2. Pengguna mengisi tanggal, waktu, dan tujuan reservasi.
3. API Gateway memvalidasi JWT dan meneruskan identitas pengguna ke Booking Service.
4. Booking Service memeriksa keberadaan dan status ruangan melalui Room Service.
5. Booking Service memvalidasi tanggal, waktu, tujuan, dan bentrok jadwal.
6. Booking disimpan ke Booking Database setelah pemeriksaan transaksi berhasil.
7. Setelah penyimpanan, Booking Service menerbitkan event `booking.created` melalui RabbitMQ.

### 4. Update Booking
1. Pengguna memilih booking miliknya yang berstatus `pending`.
2. Booking Service memvalidasi kepemilikan dan data perubahan.
3. Booking Service memeriksa konflik jadwal dan menyimpan perubahan.
4. Setelah perubahan tersimpan, Booking Service menerbitkan event `booking.updated`.

### 5. Cancel Booking
1. Pengguna membuka riwayat reservasi.
2. Pengguna memilih reservasi yang ingin dibatalkan.
3. Pengguna mengirim permintaan pembatalan.
4. Booking Service memvalidasi kepemilikan reservasi.
5. Jika status `pending` atau `confirmed`, status diubah menjadi `cancelled` (soft-cancel).
6. Setelah perubahan tersimpan, Booking Service menerbitkan event `booking.cancelled`.
7. Jadwal pada rentang waktu reservasi tersebut dapat dipesan kembali.

### 6. Administrator
1. Administrator login melalui aplikasi.
2. API Gateway memvalidasi JWT dan role administrator.
3. Administrator membuka halaman pengelolaan ruangan.
4. Administrator dapat menambahkan ruangan.
5. Administrator dapat mengubah informasi ruangan.
6. Administrator dapat menghapus ruangan sesuai aturan sistem.
7. Data ruangan dikelola oleh Room Service dan disimpan di Room Database (MySQL).

### 7. Asynchronous Communication
1. Booking Service menerbitkan event setelah perubahan booking tersimpan.
2. Publisher menggunakan exchange topic `booking.events` dan routing key event.
3. Queue durable `booking_events` menerima routing key `booking.#`.
4. Consumer memvalidasi payload, mencatat identitas event, lalu melakukan ACK.
5. Payload invalid di-NACK tanpa requeue dan diarahkan ke dead-letter queue.

Event yang digunakan: `booking.created`, `booking.updated`, dan `booking.cancelled`.
Publisher mencoba koneksi hingga tiga kali. Jika publish tetap gagal, kegagalan dicatat; karena belum ada transactional outbox, event dapat terlewat walaupun booking sudah tersimpan.

### Diagram Urutan Event

```mermaid
sequenceDiagram
    actor User
    participant FE as React Frontend
    participant GW as API Gateway
    participant BS as Booking Service
    participant DB as Booking Database
    participant PUB as RabbitMQ Publisher
    participant MQ as RabbitMQ Broker
    participant CON as RabbitMQ Consumer

    alt Create booking
        User->>FE: Submit booking
        FE->>GW: POST booking
        GW->>BS: Forward authenticated request
        BS->>DB: INSERT booking
        DB-->>BS: Return inserted row
        BS->>BS: Exit database context; commit succeeds
        BS->>PUB: Publish booking.created
        PUB->>MQ: Route with booking.created
        MQ-->>CON: Deliver via booking_events
        CON->>CON: Validate payload and log identities
        CON-->>MQ: ACK
    else Update booking
        User->>FE: Submit booking changes
        FE->>GW: PATCH booking
        GW->>BS: Forward authenticated request
        BS->>DB: UPDATE booking
        DB-->>BS: Return updated row
        BS->>BS: Exit database context; commit succeeds
        BS->>PUB: Publish booking.updated
        PUB->>MQ: Route with booking.updated
        MQ-->>CON: Deliver via booking_events
        CON->>CON: Validate payload and log identities
        CON-->>MQ: ACK
    else Cancel booking
        User->>FE: Request cancellation
        FE->>GW: DELETE booking
        GW->>BS: Forward authenticated request
        BS->>DB: Set status to cancelled
        DB-->>BS: Return updated row
        BS->>BS: Exit database context; commit succeeds
        BS->>PUB: Publish booking.cancelled
        PUB->>MQ: Route with booking.cancelled
        MQ-->>CON: Deliver via booking_events
        CON->>CON: Validate payload and log identities
        CON-->>MQ: ACK
    end
```

Publisher log format:

```text
Booking event published event_type=<type> event_id=<uuid> booking_id=<uuid>
```

Consumer log format:

```text
Processed booking event event_type=<type> event_id=<uuid> booking_id=<uuid> user_id=<uuid>
```

Booking mutation and event publication are not one atomic transaction. If
publishing fails, the booking remains saved and the event may be missing;
there is no transactional outbox. A live test matching `event_type`,
`event_id`, and `booking_id` in both logs has **not yet been performed**.
