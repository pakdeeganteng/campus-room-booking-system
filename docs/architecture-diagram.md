
# System Architecture Diagram

## Campus Room Booking System

```mermaid
flowchart TB
    USER["User / Administrator"]
    FE["React Frontend"]

    subgraph DOCKER["Docker Compose Environment"]
        GW["API Gateway - Node.js Express"]

        AUTH["Authentication Module"]
        AUTHDB[("Auth Database - PostgreSQL")]

        ROOM["Room Service - PHP Laravel"]
        ROOMDB[("Room Database - MySQL")]

        BOOK["Booking Service - Python Flask"]
        BOOKDB[("Booking Database - PostgreSQL")]

        MQ["RabbitMQ Message Broker"]
        CONSUMER["Event Consumer"]

        LOG["Structured Logging"]

        GW --> AUTH
        AUTH --> AUTHDB

        GW --> ROOM
        GW --> BOOK

        ROOM --> ROOMDB
        BOOK --> BOOKDB

        BOOK <-->|REST API| ROOM

        BOOK -->|booking.confirmed| MQ
        BOOK -->|booking.cancelled| MQ

        MQ --> CONSUMER

        GW -.-> LOG
        AUTH -.-> LOG
        ROOM -.-> LOG
        BOOK -.-> LOG
        CONSUMER -.-> LOG
    end

    USER --> FE
    FE --> GW
```

## Architecture Explanation

1. React merupakan antarmuka pengguna.
2. API Gateway menjadi pintu masuk seluruh permintaan.
3. Authentication Module menangani autentikasi dan JWT.
4. Room Service mengelola informasi ruangan.
5. Booking Service mengelola reservasi.
6. MySQL menyimpan data ruangan.
7. PostgreSQL menyimpan data autentikasi dan reservasi.
8. RabbitMQ menangani komunikasi asynchronous.
9. Event Consumer memproses event dari RabbitMQ.
10. Structured Logging mencatat aktivitas sistem.
11. Docker Compose menjalankan seluruh komponen aplikasi.
12. Timeout, Retry, dan Circuit Breaker melindungi komunikasi antarservice.
