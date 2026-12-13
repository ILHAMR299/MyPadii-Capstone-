# Rancangan Redesign MyPadi

**Status:** rancangan awal untuk ditinjau sebelum implementasi  
**Tanggal:** 5 Desember 2026  
**Tujuan:** migrasi pengalaman pengguna dari chatbot berbasis web/Telegram menjadi aplikasi mobile bercorak chatbot, mempertahankan Laravel, mengganti LLM Gemini dengan Ollama Qwen 3.5, dan mempertahankan klasifikasi penyakit padi dengan kemampuan menolak objek non-padi serta menyimpan perkembangan per petak.

## Jawaban ringkas

1. **Model klasifikasi penyakit:** pertahankan `Huyt/rice-leaf-disease-efficientnet-b0` yang sudah dipakai proyek. Model ini menerima gambar dan memilih kelas dari daftar penyakit padi yang dikenalnya; tanpa rice gate, hasilnya tidak membuktikan bahwa setiap gambar masukan benar-benar padi.
2. **Bahasa/framework mobile:** **Dart dengan Flutter** sebagai rekomendasi awal untuk satu aplikasi Android/iOS dari satu basis kode, kamera/galeri, notifikasi, dan UI chatbot yang konsisten. Flutter mendukung reuse lintas platform dan integrasi layanan perangkat. Jika tim sudah kuat di JavaScript/TypeScript dan React, React Native/Expo juga masuk akal; keputusan akhir sebaiknya mengikuti kemampuan tim dan target perangkat.
3. **Backend/database:** **pertahankan Laravel sebagai backend utama dan API**, **MySQL** sebagai basis data transaksional utama (sudah digunakan di setup lokal), **Redis** untuk queue/cache saat beban meningkat, dan object storage kompatibel S3 untuk foto. Layanan Python/FastAPI tetap menjadi layanan internal untuk model visi komputer. Ollama berjalan di lingkungan server privat dan dipanggil dari backend, bukan langsung dari aplikasi mobile.

## Temuan kondisi saat ini

- Repository berisi website Laravel, bot Telegram, Python FastAPI prediction API, dan layanan prediksi yang memakai `timm` dengan model `Huyt/rice-leaf-disease-efficientnet-b0`.
- Bot Telegram dan website admin memakai MySQL lokal yang sama. Bot menyimpan hasil analisis ke tabel telegram_analyses, lalu Laravel menampilkan riwayat tersebut. Aplikasi dijalankan langsung di Windows tanpa Docker.
- Gemini dipakai pada layanan jawaban bot; klasifikasi gambar dilakukan model visi komputer terpisah. Dalam desain baru, Qwen menangani dialog dan penjelasan berbasis hasil klasifikasi, bukan menggantikan model klasifikasi khusus.
- Model EfficientNet menghasilkan salah satu dari 17 kelas padi. Dengan sendirinya model klasifikasi tertutup akan tetap memilih kelas meski diberi foto kucing, manusia, atau tanaman lain. Penolakan objek harus dirancang dan divalidasi terpisah.

## Rekomendasi model dan batas penggunaannya

### Kandidat

| Kandidat | Kegunaan | Catatan rancangan |
|---|---|---|
| `Huyt/rice-leaf-disease-efficientnet-b0` | Klasifikasi 17 kondisi padi setelah gate meloloskan gambar | Model penyakit yang sudah dipakai proyek. Kartu model menjelaskan split berdasarkan grup daun dan melaporkan macro-F1, tetapi juga menyatakan campuran foto lab/lapangan dan belum ada validasi eksternal. Lisensi tercatat Apache-2.0. |
| `prithivMLmods/Rice-Leaf-Disease` | Kandidat pembanding klasifikasi 5 kelas berbasis SigLIP2 | Kartu melaporkan accuracy 0,9477 dan macro-F1 0,9479 pada 7.421 foto. Jumlah kelas lebih sedikit dan perlu pemeriksaan lebih lanjut untuk lisensi, data, dan kecocokan kondisi lapangan sebelum dipilih. [Kartu kandidat](https://huggingface.co/prithivMLmods/Rice-Leaf-Disease) |

Kandidat Hugging Face lain dapat menjadi eksperimen, tetapi keberadaan model terunggah bukan jaminan kualitas, lisensi yang cocok, atau kecocokan untuk wilayah dan kondisi kamera target. Jangan memilih berdasarkan accuracy kartu saja. Simpan versi/commit model, preprocessing, pemetaan label, lisensi, dan hasil evaluasi bersama setiap rilis.

### Batasan input non-padi

Saat ini tidak ada rice gate yang aktif. Layanan menjalankan classifier penyakit padi langsung setelah validasi format dan ukuran gambar. Karena classifier tersebut dilatih pada kelas-kelas penyakit padi, ia dapat memberi label padi yang keliru pada foto tanaman lain; hasilnya tidak boleh dianggap sebagai verifikasi bahwa objek adalah padi. Rice gate baru perlu ditambahkan kembali setelah kandidat diuji pada foto padi dan non-padi yang mewakili kondisi penggunaan.

**Catatan istilah:** kebutuhan yang terkonfirmasi adalah klasifikasi kondisi/penyakit dari foto. “Deteksi” dalam arti bounding box/lokasi lesi belum tampak menjadi kemampuan model proyek saat ini dan tidak diasumsikan masuk MVP. Jika memang diperlukan, perlu dataset anotasi bounding box dan model deteksi/segmentasi tersendiri.

## Arsitektur usulan

```text
Flutter mobile app
  ├─ chat, kamera/galeri, daftar petak, riwayat/timeline
  └─ HTTPS + token auth
       ↓
Laravel API (auth, aturan bisnis, orkestrasi, riwayat)
  ├─ MySQL: pengguna, petak, percakapan, observasi, prediksi
  ├─ Redis/queue: pekerjaan prediksi dan notifikasi (saat diperlukan)
  ├─ object storage privat: gambar asli/thumbnail dengan kebijakan retensi
  ├─ Python/FastAPI internal: classifier penyakit
  └─ Ollama/Qwen 3.5 privat: jawaban percakapan dan penjelasan terkontrol
```

Laravel menjadi satu-satunya API publik untuk aplikasi mobile. Aplikasi tidak menyimpan kredensial Ollama dan tidak mengakses Ollama/Python API secara langsung. Laravel memanggil Python untuk inferensi dan Qwen untuk merangkai jawaban; keluaran diagnosis terstruktur dari model visi komputer menjadi fakta sumber jawaban. Qwen tidak boleh mengubah kelas/score model atau mengarang diagnosis. Jika layanan LLM tidak tersedia, aplikasi tetap menampilkan hasil klasifikasi dan pesan panduan statis.

Ollama memerlukan mesin server yang cukup untuk model Qwen 3.5 yang dipilih, dan versi/model tag harus dipatok setelah uji beban. Katalog Ollama mencantumkan varian teks dan gambar serta ukuran unduhan berbeda; rekomendasi rancangan ini adalah memakai Qwen untuk dialog teks yang diberi data diagnosis terstruktur, bukan membuat Qwen menjadi gerbang atau classifier penyakit. [Katalog Qwen 3.5 di Ollama](https://registry.ollama.com/library/qwen3.5)

## Pilihan teknologi

### Mobile

- **Pilihan awal:** Flutter/Dart; target pertama Android, dengan iOS tetap memungkinkan dari basis kode yang sama.
- UI percakapan menyediakan bubble chat, tombol kamera/galeri, indikator proses prediksi, kartu hasil terstruktur, dan navigasi ke petak/timeline.
- Unggah gambar langsung ke Laravel melalui HTTPS. Simpan antrean draft lokal jika jaringan tidak tersedia; jangan menyatakan prediksi selesai secara offline kecuali inferensi lokal memang dibangun dan diuji.
- Opsi React Native/Expo layak bila pengalaman tim dan komponen yang tersedia lebih kuat di ekosistem JavaScript.

### Backend dan data

- **Laravel:** tetap sebagai backend/API publik, autentikasi, otorisasi, validasi, orkestrasi layanan, dan sumber kebenaran data aplikasi.
- **MySQL:** direkomendasikan sebagai database utama untuk setup konsisten lokal dan produksi. SQLite tetap cocok untuk pengembangan/demo satu pengguna, tetapi bukan target utama bila banyak pengguna dan pekerjaan paralel.
- **Redis + queue:** tambahkan ketika prediksi, notifikasi, atau proses gambar perlu berjalan async dan tahan lonjakan. Status job (`queued`, `processing`, `completed`, `failed`) memungkinkan aplikasi mobile polling atau menerima notifikasi.
- **Object storage S3-compatible:** simpan foto di luar database; database hanya menyimpan object key, metadata, checksum, izin akses, dan kebijakan retensi. URL foto harus privat/berumur singkat.
- **Python/FastAPI:** pertahankan untuk model visi komputer dan kontrak prediksi internal yang versioned.
- **Ollama:** layanan privat di server/komputer inference, tidak diekspos langsung ke internet. Pilih kuantisasi dan varian Qwen setelah uji latensi, memori, kualitas bahasa Indonesia, dan kapasitas perangkat.

## Pengalaman pengguna inti

1. Pengguna membuat **petak** dengan nama, lokasi opsional, varietas opsional, tanggal tanam, dan tanggal perkiraan tanam jika diketahui.
2. Pengguna memilih petak, lalu mengirim foto lewat chat. Aplikasi memberi panduan singkat untuk fokus pada daun/tanaman padi, cahaya cukup, dan tidak blur.
3. Backend membuat observasi dengan waktu, petak, tahap pertumbuhan jika diketahui, dan status proses.
4. Sistem menjalankan classifier penyakit padi setelah validasi file. Karena rice gate tidak aktif, UI perlu menjelaskan bahwa hasil merupakan prediksi kelas penyakit dan bukan konfirmasi bahwa objek pasti padi.
5. Hasil yang diterima ditampilkan sebagai kartu: kondisi terprediksi, tingkat keyakinan/tingkat kepastian, waktu, gambar, versi model, saran umum yang bersumber dari basis pengetahuan terkurasi, serta batasan bahwa hasil adalah dukungan skrining.
6. Pengguna dapat membuka percakapan lanjutan. Qwen menerima konteks terbatas berupa hasil terstruktur, riwayat observasi yang relevan, dan konten panduan terkurasi; bukan kebebasan untuk mendiagnosis dari teks saja.
7. Observasi baru ditambahkan ke **timeline petak**. Perkembangan dihitung dari catatan bertanggal yang berulang, bukan disimpulkan dari satu foto. Aplikasi menandai perubahan hasil/score dan menunjukkan foto-foto sebelumnya berdampingan.

## Data inti yang perlu dimodelkan

| Entitas | Isi utama |
|---|---|
| User | akun, preferensi bahasa, status |
| Plot (Petak) | pemilik, nama, lokasi opsional, varietas, tanggal tanam, metadata |
| Observation (Observasi) | petak, waktu foto, tahap pertumbuhan opsional, object key, kualitas foto, status inferensi |
| Prediction (Prediksi) | observation, label/top-k, skor, versi model, versi preprocessing, alasan abstain |
| Conversation / Message | user, petak/observasi opsional, role, konten, waktu, referensi sumber jawaban |
| ModelRelease | model id/commit, label map, threshold, tanggal rilis, metrik evaluasi |

Data gambar adalah data sensitif operasional: definisikan persetujuan, retensi/penghapusan, pembatasan akses, backup, dan apakah gambar boleh digunakan untuk pelatihan ulang. Lokasi petak harus opsional dan aksesnya dibatasi.

## Timeline perkembangan padi

- Satu petak mempunyai kumpulan observasi kronologis yang bisa difilter menurut rentang waktu.
- Setiap titik timeline menautkan foto, tanggal/jam, tahap pertumbuhan yang diberikan pengguna, prediksi, skor, dan catatan pengguna.
- Grafik penyakit hanya membandingkan prediksi dari model/versi yang sebanding; perubahan versi ditandai agar tidak memberi kesan tren biologis palsu.
- Tahap pertumbuhan (misalnya fase vegetatif, generatif, pemasakan) dikumpulkan sebagai input pengguna atau data panduan yang dapat dikoreksi. Jangan mengekstrapolasi fase dari foto daun tanpa model yang divalidasi.
- Pengguna dapat menandai “hasil tidak sesuai” untuk review. Koreksi ini tidak otomatis menjadi label training tanpa proses kurasi.

## Kontrak respons prediksi (konseptual)

Hasil layanan internal sebaiknya memuat `status`, `is_rice`, `gate_confidence`, `predicted_class`, `top_k`, `confidence`, `abstain_reason`, `model_id`, `model_version`, dan `preprocessing_version`. Untuk non-padi atau ketidakpastian, `predicted_class` kosong dan respons berisi instruksi foto ulang. API publik Laravel menyajikan skema stabil yang tidak membocorkan detail infrastruktur internal.

## Tahapan implementasi setelah rancangan disetujui

1. **Validasi kebutuhan:** sepakati Android/iOS, pengguna awal, wilayah/bahasa, kelas penyakit yang wajib, konektivitas, siapa yang mengelola model dan Ollama.
2. **Validasi data/model:** audit lisensi, label, duplikasi/leakage, serta data lapangan lokal; susun foto evaluasi lapangan; tetapkan metrik dan ambang abstain.
3. **Fondasi backend:** rapikan API Laravel, auth mobile, schema petak/observasi/prediksi, storage privat dan status pekerjaan.
4. **Integrasi AI:** Python classifier penyakit; Ollama/Qwen untuk jawaban dengan output terkontrol dan fallback.
5. **MVP mobile:** chat, unggah foto, hasil prediksi, daftar petak, timeline, dan riwayat.
6. **Pilot terbatas:** uji pada perangkat dan foto lapangan di wilayah target; tinjau false acceptance, false rejection, latensi, kualitas saran, dan usability sebelum rilis lebih luas.

## Keputusan yang diminta sebelum desain teknis rinci

- Apakah rilis pertama Android saja atau Android dan iOS?
- Apakah model inference dan Ollama tersedia di server pusat dengan internet, atau harus mendukung operasi lapangan tanpa koneksi?
- Penyakit/kelas yang wajib ditampilkan mengikuti 17 kelas model saat ini, atau akan ditetapkan ulang oleh ahli agronomi Indonesia?
- Apakah timeline perlu menyimpan tahap pertumbuhan dan lokasi petak, atau foto bertanggal saja cukup untuk MVP?

## Referensi

- [Model EfficientNet yang sudah dipakai proyek](https://huggingface.co/Huyt/rice-leaf-disease-efficientnet-b0)
- [Kandidat model SigLIP2 di Hugging Face](https://huggingface.co/prithivMLmods/Rice-Leaf-Disease)
- [Dokumentasi arsitektur Flutter](https://docs.flutter.dev/resources/architectural-overview)
- [Katalog model Qwen 3.5 Ollama](https://registry.ollama.com/library/qwen3.5)
