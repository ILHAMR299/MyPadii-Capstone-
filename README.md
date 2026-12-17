# MyPadi

Aplikasi MyPadi terdiri dari website admin Laravel, bot Telegram, dan layanan analisis gambar Python. Bot menyimpan hasil analisis ke MySQL; website admin membaca riwayat dari database yang sama.

## Menjalankan secara lokal di Windows

### 1. Siapkan MySQL

Jalankan MySQL lokal, misalnya melalui XAMPP. Buat database mypadi dengan karakter utf8mb4 melalui phpMyAdmin atau MySQL CLI:

    CREATE DATABASE mypadi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

Website dan bot harus memakai host, port, nama database, username, dan password MySQL yang sama. Setelan contoh menggunakan MySQL lokal XAMPP: 127.0.0.1 pada port 3306, database mypadi, pengguna root tanpa password. Sesuaikan jika konfigurasi MySQL Anda berbeda.

### 2. Siapkan Laravel

Dari folder web-laravel, buat file .env dari contoh hanya jika file tersebut belum ada. Jangan menimpa .env yang sudah berisi APP_KEY atau konfigurasi lokal:

    if (!(Test-Path .env)) { Copy-Item .env.example .env }
    composer install
    if (-not (Select-String -Path .env -Pattern '^APP_KEY=.+')) { php artisan key:generate }
    php artisan migrate
    php artisan db:seed --class=AdminUserSeeder

Jalankan website di terminal ini:

    php artisan serve

Website tersedia di http://127.0.0.1:8000. Jika aset frontend belum tersedia, jalankan npm install lalu npm run dev di terminal lain pada folder yang sama. Seeder admin yang tersedia menggunakan akun lokal admin dengan kata sandi admin123.

### 3. Siapkan Ollama untuk konsultasi

Analisis penyakit tetap memakai model visi lokal dan penjelasan hasil tetap memakai Gemini. Mode konsultasi teks menggunakan Ollama lokal. Model default proyek adalah `qwen3.5:2b`; model tidak diunduh otomatis. Pastikan model tersebut sudah terpasang di Ollama dan server Ollama berjalan. `OLLAMA_NUM_PREDICT=-1` menghilangkan batas token keluaran; `OLLAMA_NUM_CTX=8192` memberi ruang konteks lebih besar agar system prompt, riwayat, dan jawaban panjang muat bersama. Timeout default adalah 300 detik. Context window yang lebih besar memakai lebih banyak memori komputer. Periksa model dengan:

    ollama list
    ollama serve

Jika nama model lokal berbeda, sesuaikan `OLLAMA_MODEL` di `.env`.

### 4. Siapkan bot Telegram dan Python

Dari folder utama proyek, buat .env dari contoh hanya jika belum ada. Jangan menimpa file yang sudah berisi BOT_TOKEN. Isi BOT_TOKEN dan GEMINI_API_KEY, lalu pastikan nilai MYPADI_DB_HOST, MYPADI_DB_PORT, MYPADI_DB_NAME, MYPADI_DB_USER, dan MYPADI_DB_PASSWORD sesuai dengan konfigurasi DB_* Laravel. `OLLAMA_BASE_URL` dan `OLLAMA_MODEL` dapat disesuaikan jika server atau model berbeda.

Buat virtual environment dan instal dependency:

    python -m venv venv
    venv\Scripts\python.exe -m pip install -r requirements.txt

Jalankan migrasi Laravel setelah file `.env` database siap, dari `web-laravel`:

    php artisan migrate

Jalankan bot di terminal lain dari folder utama:

    venv\Scripts\python.exe main.py

Bot menyediakan `/start`, `/deteksi`, `/konsultasi`, dan `/riwayat`. Hasil analisis Telegram tersimpan di `telegram_analyses` dan dapat dilihat di website admin atau melalui `/riwayat`. Percakapan konsultasi Ollama tersimpan terpisah di `telegram_conversations`, terbatas per ID pengguna Telegram; `/start` mengakhiri mode konsultasi dan menghapus memori percakapan model pengguna tersebut. Foto tidak disimpan oleh integrasi ini.

## Layanan Python API opsional

API FastAPI tetap tersedia untuk integrasi lain, tetapi website admin dan bot Telegram tidak membutuhkannya untuk berbagi riwayat. Untuk menjalankannya secara manual dari folder utama:

    venv\Scripts\python.exe -m uvicorn app:app --app-dir python-api --reload --port 8001
