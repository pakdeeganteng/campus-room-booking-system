# Day 9 — RabbitMQ Runtime Evidence

## Status aktual

- Satu file Compose ditemukan: `docker-compose.yml`. Container `campus-rabbitmq` berstatus `Up` dan `healthy`; port TCP 5672 menerima koneksi.
- RabbitMQ Management UI di `http://127.0.0.1:15672/` merespons HTTP 200 tanpa autentikasi. Ini hanya membuktikan UI dapat dijangkau, bukan bahwa login administrator berhasil.
- Nilai `RABBITMQ_USER` dan `RABBITMQ_PASSWORD` pada konfigurasi lokal Booking Service terisi. Nilainya tidak dibaca ke laporan maupun ditampilkan.
- Container memiliki variabel bootstrap user dan password, tetapi keduanya tidak cocok dengan pasangan pada `.env` Booking Service. Karena RabbitMQ menggunakan volume persisten, variabel bootstrap tersebut bukan bukti bahwa akun itu masih aktif atau dapat dipakai untuk autentikasi.
- `RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_VHOST`, dan `RABBITMQ_EXCHANGE` tidak terisi pada konfigurasi lokal saat diperiksa. Aplikasi menggunakan default dari `booking-service/app/config.py`: `127.0.0.1`, `5672`, `/`, dan `booking.events`.
- Nama variabel di aplikasi, `booking-service/.env.example`, dan konfigurasi Compose cocok. Broker Compose menggunakan volume persisten `rabbitmq_data`; nilai bootstrap Compose tidak otomatis mengganti akun pada volume broker yang sudah ada.
- Uji koneksi Pika gagal saat autentikasi: broker mengembalikan `403 ACCESS_REFUSED` untuk mekanisme PLAIN. Pasangan kredensial yang dimuat aplikasi tidak diterima broker aktif. Bukti ini belum membedakan apakah akun tidak ada, password tidak cocok, atau akun dikelola dengan nilai lain pada volume persisten.

## Dampak pada pengujian

Karena autentikasi ditolak, pengujian berhenti sebelum operasi AMQP terautentikasi. Izin vhost, deklarasi exchange/queue, publisher confirm, binding, publish, consume, ACK, dan bukti kecocokan identitas event belum terverifikasi terhadap broker.

Tidak ada event yang dipublikasikan, Consumer tidak dijalankan, dan tidak ada booking yang dibuat atau diubah selama pemeriksaan ini. Belum ada `event_type`, `event_id`, atau `booking_id` runtime untuk dicocokkan.

## Kebutuhan izin dan pemeriksaan autentikasi yang disiapkan

Publisher dan Consumer sama-sama mendeklarasikan exchange `booking.events` dan `booking.events.dlx`, queue `booking_events` dan `booking_events.failed`, serta binding `booking.#` dan `#`. Akun aplikasi memerlukan izin configure untuk deklarasi resource tersebut, read pada exchange/queue yang digunakan untuk binding dan konsumsi, serta write pada exchange/queue yang digunakan untuk publish dan binding. Administrator perlu memastikan pola izin pada vhost mencakup keempat resource tersebut.

Setelah administrator mengonfirmasi akun aktif dan kredensial tersedia secara lokal, pemeriksaan autentikasi berikut dapat dijalankan dari folder `booking-service`. Skrip hanya mencetak status dan jenis error; tidak mencetak nilai konfigurasi. Skrip ini **belum dijalankan** karena konfirmasi administrator belum tersedia.

```powershell
@'
import pika
from app.config import get_rabbitmq_config

try:
    config = get_rabbitmq_config()
    parameters = pika.ConnectionParameters(
        host=config["host"],
        port=config["port"],
        virtual_host=config["virtual_host"],
        credentials=pika.PlainCredentials(
            config["username"],
            config["password"]
        ),
        connection_attempts=1,
        socket_timeout=5
    )
    connection = pika.BlockingConnection(parameters)
    connection.close()
except Exception as error:
    print(f"AMQP_AUTH=FAILED error_type={type(error).__name__}")
    raise SystemExit(1)

print("AMQP_AUTH=SUCCESS")
'@ | .\.venv\Scripts\python.exe -
```

`python -m unittest discover -s tests -v` lulus: 46 tes. Tes Publisher dan Consumer yang tercakup memakai mock; kelulusan tersebut bukan bukti integrasi broker. `pytest` tidak tersedia di virtual environment Booking Service, jadi tes dijalankan dengan runner `unittest` yang digunakan file tes.

API Gateway lulus 6 tes (`npm test`). Frontend `npm run lint` dan `npm run build` juga lulus.

## Langkah lokal untuk membuka blocker

1. Secara lokal, minta administrator broker memverifikasi akun aplikasi yang aktif dan aksesnya ke vhost Booking Service; lalu pastikan `booking-service/.env` memakai pasangan kredensial akun aktif tersebut. Jangan kirim username atau password ke chat, dan jangan mengubah atau mereset volume lama.
2. Pastikan akun tersebut memiliki hak yang dibutuhkan pada exchange `booking.events`, dead-letter exchange `booking.events.dlx`, queue `booking_events`, dan dead-letter queue `booking_events.failed`. Publisher mendeklarasikan serta menulis ke exchange; Consumer mendeklarasikan topologi dan membaca queue.
3. Untuk proses yang berjalan langsung di host, default host/port aplikasi adalah `127.0.0.1:5672`. Jika Booking Service dijalankan sebagai container pada Compose yang sama, host harus mengarah ke service `rabbitmq`.
4. Setelah autentikasi berhasil, ulangi tes koneksi lalu jalankan Consumer dan publikasikan event sintetis `booking.created`, `booking.updated`, dan `booking.cancelled`. Catat hanya identitas event sintetis, lalu cocokkan `event_type`, `event_id`, dan `booking_id` pada log Publisher dan Consumer.

**Status Day 9: BELUM SELESAI.** Bukti publish–consume end-to-end masih tertunda sampai autentikasi broker dan izin akun diperbaiki secara lokal.
