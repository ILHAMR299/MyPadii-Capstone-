# MyPadi

Satu repository untuk website Laravel, bot Telegram, dan layanan prediksi Python.

## Alur prediksi

Website mengirim file gambar ke `POST /api/predict` pada Laravel. Laravel memvalidasi file, lalu meneruskannya sebagai multipart upload ke `POST /predict` pada Python API. API Python memanggil layanan model yang juga dipakai bot Telegram.

```text
Browser -> Laravel (/api/predict) -> Python API (/predict) -> model EfficientNet
Telegram bot -------------------------------> layanan prediksi Python
```

## Menjalankan semua layanan dengan Docker Compose

1. Salin `.env.example` menjadi `.env`, lalu isi `BOT_TOKEN` dan `GEMINI_API_KEY` jika bot ingin digunakan.
2. Salin `web-laravel/.env.example` menjadi `web-laravel/.env`, lalu buat `APP_KEY` dengan `php artisan key:generate` dari folder Laravel.
3. Jalankan `docker compose up --build` dari folder utama untuk website dan API. Tambahkan `--profile bot` untuk menjalankan bot Telegram juga.
4. Laravel tersedia di `http://localhost:8000`. Python API hanya tersedia di jaringan internal Compose; health check ada di `/health`.

Endpoint Laravel untuk integrasi tersedia di `POST http://localhost:8000/api/predict`. Kirim file gambar sebagai field multipart bernama `image`.

Model diunduh dan disimpan pada volume Docker `model-cache` saat prediksi pertama. Jangan masukkan `.env`, `venv/`, `vendor/`, atau cache model ke repository.

## Menjalankan layanan secara lokal

- Python API: aktifkan virtual environment, instal dependency dari `requirements.txt`, lalu jalankan `uvicorn app:app --app-dir python-api --reload --port 8000`.
- Bot: jalankan `python main.py` dari folder utama setelah mengisi `.env`.
- MySQL: buka XAMPP Control Panel dan klik **Start** pada MySQL. Database `mypadi` memakai setelan lokal XAMPP di `web-laravel/.env`; konfigurasi tersebut bisa diubah jika username atau kata sandi MySQL Anda berbeda.
- Laravel: jalankan `php artisan serve` dari folder `web-laravel`. Untuk instalasi baru, buat database `mypadi` di phpMyAdmin, lalu jalankan `php artisan migrate`. Pada database lokal yang sudah disiapkan, migrasi dan akun SQLite yang ada sudah dipindahkan.
- Python API: atur `MYPADI_PREDICTION_URL=http://127.0.0.1:8000` di `web-laravel/.env`.
