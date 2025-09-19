# Mobile Logger

Mobile Logger adalah sebuah aplikasi web lengkap yang berfungsi sebagai server pusat untuk mengumpulkan, menyimpan, dan melihat file log dari berbagai aplikasi mobile. Aplikasi ini dilengkapi dengan sistem otentikasi pengguna, hak akses berbasis paket aplikasi, dan antarmuka web untuk memudahkan peninjauan log.

## Fitur Utama

- **API Endpoint**: Endpoint yang aman untuk menerima unggahan file log dari klien mobile.
- **Pemrosesan Latar Belakang**: Menggunakan Celery dan Redis untuk memproses file log secara asinkron, memastikan respons API yang cepat.
- **Manajemen Pengguna & Hak Akses**: Sistem login untuk pengguna web, di mana setiap pengguna hanya dapat melihat log dari `package_id` yang telah diizinkan untuk mereka.
- **Dukungan Multi-Database**: Fleksibel untuk berjalan dengan PostgreSQL atau MySQL.
- **Migrasi Database**: Menggunakan `Flask-Migrate` (Alembic) untuk manajemen skema database yang terstruktur dan dapat dilacak.
- **Antarmuka Web**: Tampilan web yang bersih dan modern (menggunakan Bootstrap) untuk login dan melihat log.
- **Siap Kontainer**: Sepenuhnya dikonfigurasi untuk dijalankan dengan Docker dan Docker Compose.

## Tumpukan Teknologi (Tech Stack)

- **Backend**: Flask
- **Database**: SQLAlchemy ORM, PostgreSQL / MySQL
- **Antrian Tugas**: Celery
- **Message Broker**: Redis
- **Migrasi DB**: Flask-Migrate
- **Otentikasi**: Flask-Login
- **Server Produksi (dalam Docker)**: Gunicorn
- **Kontainerisasi**: Docker, Docker Compose

---

## Penggunaan API

### Endpoint Unggah Log

- **URL**: `/logs/upload`
- **Metode**: `POST`
- **Tipe Form**: `multipart/form-data`
- **Header**: `Authorization: Bearer <access_token>` (Gunakan token yang di-generate untuk user)
- **Form Fields**:
  - `package_id` (string): ID unik paket aplikasi Anda (misal: `com.example.myapp`).
  - `device_id` (string): ID unik perangkat.
  - `log_file` (file): File log yang akan diunggah.

### Format File Log

Agar dapat dibaca oleh sistem, setiap entri di dalam file log yang diunggah **harus** mengikuti format yang telah ditentukan. Sebuah file bisa berisi beberapa entri.

Setiap entri harus memiliki struktur sebagai berikut:

```
--- API Error Log ---
Timestamp: YYYY-MM-DD HH:MM:SS.ms
[...konten log Anda di sini, bisa beberapa baris...]
--- End Log Entry ---
```

**Contoh Isi File `my_app.log`:**

```log
--- API Error Log ---
Timestamp: 2025-09-15 10:30:05.123
User failed to login. Reason: Incorrect password.
UserID: 12345
--- End Log Entry ---
--- API Error Log ---
Timestamp: 2025-09-15 10:32:17.456
Network request to /api/data failed.
Status: 503
Response: Service Unavailable
--- End Log Entry ---
```

---

## Panduan Memulai (Getting Started)

Metode yang sangat disarankan untuk menjalankan aplikasi ini adalah menggunakan Docker Compose.

### Prasyarat

- Docker
- Docker Compose

### 1. Konfigurasi Environment

Salin file contoh environment dan sesuaikan isinya jika perlu.

```bash
cp conf/.env.example conf/.env
```

Buka `conf/.env` dan atur variabel seperti `SECRET_KEY` dan detail koneksi database.

### 2. Pilih Database Backend

Aplikasi ini dapat berjalan dengan PostgreSQL atau MySQL. Anda dapat memilihnya di `docker-compose.yml`.

**Untuk menggunakan PostgreSQL (default):**

1.  Di `conf/.env`, pastikan `DB_TYPE=postgres` dan `DB_HOST=db_postgres`.
2.  Di `docker-compose.yml`, pastikan layanan `db_postgres` tidak di-comment dan `db_mysql` di-comment.
3.  Pastikan `depends_on` di layanan `ml-app` dan `ml-worker` menunjuk ke `db_postgres`.

**Untuk menggunakan MySQL:**

1.  Di `conf/.env`, ubah `DB_TYPE=mysql`, `DB_HOST=db_mysql`, dan `DB_PORT=3306`.
2.  Di `docker-compose.yml`, comment layanan `db_postgres` dan uncomment layanan `db_mysql` (termasuk volumenya).
3.  Ubah `depends_on` di layanan `ml-app` dan `ml-worker` agar menunjuk ke `db_mysql`.

### 3. Jalankan Aplikasi

Gunakan Docker Compose untuk membangun image dan menjalankan semua layanan (API, worker, database, dan Redis).

```bash
docker-compose up --build -d
```

- `-d` akan menjalankan kontainer di latar belakang (detached mode).
- Aplikasi web akan dapat diakses di `http://localhost:5001`.

### 4. Menghentikan Aplikasi

```bash
docker-compose down
```

---

## Manajemen Aplikasi

Beberapa tugas manajemen dilakukan melalui perintah `flask`.

### Migrasi Database

Setiap kali Anda mengubah model di `app/models.py`, Anda perlu membuat dan menerapkan migrasi baru.

```bash
# 1. Membuat skrip migrasi baru
docker-compose exec ml-app flask db migrate -m "Pesan deskriptif tentang perubahan"

# 2. Menerapkan migrasi ke database
docker-compose exec ml-app flask db upgrade
```

### Inisialisasi Data Awal (Seeder)

Setelah migrasi pertama kali diterapkan, Anda dapat mengisi database dengan data awal yang penting menggunakan perintah `seed`.

- **Menjalankan Seeder:**
  Perintah ini akan membuat pengguna `superadmin` (lengkap dengan password acak yang akan ditampilkan) dan mengatur nilai default untuk `log_retention_days`.

  ```bash
  docker-compose exec ml-app flask database seed
  ```

### Manajemen Pengguna & Akses (CLI)

Pengguna dan hak aksesnya dikelola melalui perintah command-line. Jalankan perintah ini dari mesin host Anda.

- **Membuat Pengguna Standar:**
  Perintah ini akan otomatis men-generate dan menampilkan access token.

  ```bash
  docker-compose exec ml-app flask user create <username> <password>
  ```

- **Membuat Pengguna Admin:**
  Seorang admin memiliki akses ke semua paket aplikasi secara otomatis.

  ```bash
  docker-compose exec ml-app flask user create <username> <password> --admin
  ```

- **Membuat/Reset Access Token:**
  Gunakan ini untuk men-generate token bagi pengguna yang sudah ada.

  ```bash
  docker-compose exec ml-app flask user generate-token <username>
  ```

- **Memberikan Akses Paket ke Pengguna:**
  (Tidak diperlukan untuk pengguna admin).

  ```bash
  docker-compose exec ml-app flask package grant <username> <package_id>
  ```

- **Mencabut Akses Paket dari Pengguna:**
  ```bash
  docker-compose exec ml-app flask package revoke <username> <package_id>
  ```

## Struktur Proyek

```
/mobile-logger
├── app/                # Direktori utama aplikasi Flask
│   ├── models.py       # Model database SQLAlchemy
│   ├── routes/         # Blueprints untuk API dan rute web
│   ├── services/       # Logika bisnis
│   ├── templates/      # Template HTML Jinja2
│   └── __init__.py     # Factory aplikasi create_app()
├── migrations/         # File migrasi database (dihasilkan oleh Flask-Migrate)
├── conf/               # File konfigurasi, termasuk .env
├── celery_worker.py    # Entrypoint untuk Celery
├── docker-compose.yml  # Konfigurasi layanan Docker
├── Dockerfile          # Definisi image Docker untuk aplikasi
├── entrypoint.sh       # Skrip untuk memulai proses di dalam kontainer
└── requirements.txt    # Dependensi Python
```
