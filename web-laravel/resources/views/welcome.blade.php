<!doctype html>
<html lang="id" data-type="software" data-radius="soft" data-buttons="solid" data-motion="live">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="theme-color" content="#173d30">
    <meta name="page-type" content="software">
    <meta name="site-kind" content="software">
    <meta name="description" content="Pantau hasil identifikasi kesehatan tanaman padi di MyPadi.">
    <title>MyPadi | Monitoring kesehatan padi</title>
    <link rel="icon" href="{{ asset('assets/icons/mypadi.svg') }}" type="image/svg+xml">
    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
<body>
    <a class="skip-link" href="#main-content">Lewati ke konten utama</a>
    <div class="app-shell">
        <aside class="sidebar -translate-x-full lg:translate-x-0" id="sidebar" aria-label="Navigasi utama">
            <a class="brand" href="#dashboard" data-page-link="dashboard" aria-label="MyPadi, buka dashboard">
                <span class="brand-mark" aria-hidden="true"><img src="{{ asset('assets/icons/mypadi.svg') }}" width="40" height="40" alt=""></span>
                <span class="brand-copy"><strong>MyPadi</strong><small>Pemantauan padi</small></span>
            </a>

            <div class="nav-label">Ruang kerja</div>
            <nav class="primary-nav" aria-label="Halaman">
                <button class="nav-item is-active" type="button" data-page="dashboard" aria-current="page">
                    <i class="nav-icon" data-lucide="layout-dashboard" aria-hidden="true"></i><span>Ringkasan</span>
                </button>
                <button class="nav-item" type="button" data-page="monitoring">
                    <i class="nav-icon" data-lucide="activity" aria-hidden="true"></i><span>Monitoring</span>
                </button>
                <button class="nav-item" type="button" data-page="diseases">
                    <i class="nav-icon" data-lucide="leaf" aria-hidden="true"></i><span>Informasi penyakit</span>
                </button>
            </nav>

            <div class="sidebar-bottom">
                <div class="sidebar-note">
                    <span class="note-kicker">Pratinjau prototype</span>
                    <p>Data yang terlihat di halaman ini adalah simulasi.</p>
                </div>
                <div class="profile-row">
                    <span class="profile-initials" aria-hidden="true">AD</span>
                    <span><strong>Administrator</strong><small>Panel monitoring</small></span>
                </div>
                <form class="logout-form" action="{{ route('logout') }}" method="post" data-logout-form>
                    @csrf
                    <button class="logout-button" type="submit">
                        <i class="icon" data-lucide="log-out" aria-hidden="true"></i>
                        <span>Keluar</span>
                    </button>
                </form>
            </div>
        </aside>

        <main class="main-area" id="main-content" tabindex="-1">
            <header class="topbar">
                <button class="mobile-menu" id="menu-toggle" type="button" aria-label="Buka navigasi" aria-expanded="false" aria-controls="sidebar">
                    <i class="icon" data-lucide="menu" aria-hidden="true"></i>
                </button>
                <div class="breadcrumbs"><span>MyPadi</span><span class="crumb-divider">/</span><span id="current-crumb">Ringkasan</span></div>
                <div class="topbar-meta"><span class="demo-indicator"><i></i> Mode simulasi</span><span class="topbar-date" id="today-date"></span></div>
            </header>

            <div class="page-content">
                <section class="page-view is-visible" data-view="dashboard" aria-labelledby="dashboard-title">
                    <div class="page-heading heading-with-action">
                        <div>
                            <p class="eyebrow">Pantau kondisi tanaman</p>
                            <h1 id="dashboard-title">Ringkasan monitoring</h1>
                            <p class="page-lede">Lihat hasil identifikasi daun padi dan aktivitas terbaru.</p>
                        </div>
                        <button class="button button-primary" type="button" data-open-upload>
                            <i class="button-icon" data-lucide="scan-line" aria-hidden="true"></i> Coba prediksi gambar
                        </button>
                    </div>

                    <div class="simulation-banner" role="note">
                        <i class="banner-icon" data-lucide="info" aria-hidden="true"></i>
                        <p><strong>Pratinjau prototype.</strong> Angka dan riwayat di bawah hanya data simulasi, bukan catatan hasil deteksi.</p>
                    </div>

                    <div class="metric-grid" aria-label="Ringkasan data simulasi">
                        <article class="metric-card metric-primary">
                            <div class="metric-top"><span>Total deteksi</span></div>
                            <strong class="metric-value">24</strong>
                            <span class="metric-caption">data simulasi</span>
                        </article>
                        <article class="metric-card">
                            <div class="metric-top"><span>Tanaman sehat</span></div>
                            <strong class="metric-value">12</strong>
                            <span class="metric-caption">dari 24 sampel simulasi</span>
                        </article>
                        <article class="metric-card">
                            <div class="metric-top"><span>Perlu ditinjau</span></div>
                            <strong class="metric-value">4</strong>
                            <span class="metric-caption">contoh status review</span>
                        </article>
                        <article class="metric-card metric-classes">
                            <div class="metric-top"><span>Kelas target</span></div>
                            <strong class="metric-value">4 kelas</strong>
                            <span class="metric-caption">sesuai ruang lingkup capstone</span>
                        </article>
                    </div>

                    <div class="dashboard-grid">
                        <section class="panel distribution-panel" aria-labelledby="distribution-title">
                            <div class="panel-heading">
                                <div><p class="eyebrow">Komposisi contoh</p><h2 id="distribution-title">Sebaran hasil deteksi</h2></div>
                                <span class="panel-period">Simulasi</span>
                            </div>
                            <div class="distribution-body">
                                <div class="ring-chart" role="img" aria-label="Diagram simulasi sebaran hasil, 12 sehat dan 12 terklasifikasi penyakit">
                                    <div class="ring-center"><strong>24</strong><span>sampel</span></div>
                                </div>
                                <div class="legend-list">
                                    <div class="legend-row"><i class="legend-dot healthy"></i><span>Sehat</span><strong>12</strong></div>
                                    <div class="legend-row"><i class="legend-dot blast"></i><span>Blas daun</span><strong>6</strong></div>
                                    <div class="legend-row"><i class="legend-dot blight"></i><span>Hawar daun bakteri</span><strong>4</strong></div>
                                    <div class="legend-row"><i class="legend-dot brown"></i><span>Bercak cokelat</span><strong>2</strong></div>
                                </div>
                            </div>
                            <p class="panel-footnote">Visualisasi contoh untuk menunjukkan bentuk dashboard.</p>
                        </section>

                        <section class="panel flow-panel" aria-labelledby="flow-title">
                            <div class="panel-heading"><div><p class="eyebrow">Alur sistem</p><h2 id="flow-title">Dari foto ke monitoring</h2></div></div>
                            <ol class="flow-list">
                                    <li><span class="flow-icon"><i class="icon" data-lucide="image" aria-hidden="true"></i></span><span><strong>Foto daun dikirim</strong><small>Melalui Telegram Bot</small></span></li>
                                    <li><span class="flow-icon"><i class="icon" data-lucide="cpu" aria-hidden="true"></i></span><span><strong>Model membuat klasifikasi</strong><small>EfficientNet-B0 melalui FastAPI</small></span></li>
                                    <li><span class="flow-icon"><i class="icon" data-lucide="chart-no-axes-column" aria-hidden="true"></i></span><span><strong>Hasil dipantau</strong><small>Melalui dashboard web</small></span></li>
                            </ol>
                            <button class="text-link" type="button" data-page-link="monitoring">Buka halaman monitoring <i class="icon" data-lucide="arrow-up-right" aria-hidden="true"></i></button>
                        </section>
                    </div>

                    <section class="panel recent-panel" aria-labelledby="recent-title">
                            <div class="panel-heading recent-heading">
                            <div><p class="eyebrow">Aktivitas</p><h2 id="recent-title">Deteksi terbaru</h2></div>
                            <button class="button button-secondary" type="button" data-page-link="monitoring">Lihat semua</button>
                        </div>
                        <div class="table-wrap">
                            <table class="data-table">
                                <thead><tr><th>Foto</th><th>Hasil klasifikasi</th><th>Keyakinan</th><th>Status</th><th>Waktu</th><th><span class="sr-only">Aksi</span></th></tr></thead>
                                <tbody id="recent-rows"></tbody>
                            </table>
                        </div>
                        <div class="empty-state" id="recent-empty" hidden>
                            <i class="empty-icon" data-lucide="database" aria-hidden="true"></i>
                            <strong>Belum ada hasil tersimpan</strong>
                            <p>Riwayat akan muncul di sini setelah terhubung ke data aplikasi.</p>
                        </div>
                    </section>
                </section>

                <section class="page-view" data-view="monitoring" aria-labelledby="monitoring-title" hidden>
                    <div class="page-heading">
                        <p class="eyebrow">Catatan identifikasi</p>
                        <h1 id="monitoring-title">Monitoring deteksi</h1>
                        <p class="page-lede">Telusuri hasil klasifikasi daun padi yang diterima sistem.</p>
                    </div>
                    <div class="simulation-banner" role="note">
                            <i class="banner-icon" data-lucide="info" aria-hidden="true"></i>
                        <p><strong>Data contoh.</strong> Baris pada tabel ditampilkan untuk pratinjau interaksi pencarian dan filter.</p>
                    </div>
                    <section class="panel table-panel" aria-label="Riwayat deteksi">
                        <div class="filter-bar">
                            <label class="search-field"><i class="search-icon" data-lucide="search" aria-hidden="true"></i><span class="sr-only">Cari hasil deteksi atau pengguna</span><input id="record-search" type="search" placeholder="Cari hasil" autocomplete="off"></label>
                            <label class="select-field"><span class="sr-only">Filter status</span><select id="status-filter"><option value="all">Semua status</option><option value="review">Perlu ditinjau</option><option value="complete">Selesai</option></select><i data-lucide="chevron-down" aria-hidden="true"></i></label>
                            <span class="row-count" id="row-count" aria-live="polite"></span>
                        </div>
                        <div class="table-wrap">
                            <table class="data-table monitoring-table">
                            <thead><tr><th>Foto</th><th>Hasil klasifikasi</th><th>Keyakinan</th><th>Status</th><th>Waktu deteksi</th><th><span class="sr-only">Aksi</span></th></tr></thead>
                                <tbody id="monitoring-rows"></tbody>
                            </table>
                        </div>
                        <div class="empty-state" id="filter-empty" hidden>
                            <i class="empty-icon" data-lucide="search" aria-hidden="true"></i>
                            <strong>Tidak ada hasil yang cocok</strong>
                            <p>Coba kata kunci atau status yang berbeda.</p>
                        </div>
                        <div class="table-footer"><span>Data simulasi untuk prototype</span><span>4 contoh hasil</span></div>
                    </section>
                </section>

                <section class="page-view" data-view="diseases" aria-labelledby="diseases-title" hidden>
                    <div class="page-heading">
                        <p class="eyebrow">Referensi klasifikasi</p>
                        <h1 id="diseases-title">Informasi penyakit</h1>
                        <p class="page-lede">Kelas target yang digunakan pada ruang lingkup sistem capstone.</p>
                    </div>
                    <div class="simulation-banner" role="note">
                            <i class="banner-icon" data-lucide="info" aria-hidden="true"></i>
                        <p><strong>Pratinjau prototype.</strong> Uraian gejala dan penanganan belum diisi dari basis data.</p>
                    </div>
                    <div class="disease-grid" id="disease-grid"></div>
                </section>
            </div>
        </main>
    </div>

    <div class="logout-dialog" id="logout-confirmation" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="logout-title" aria-describedby="logout-description" tabindex="-1">
        <section class="dialog-card max-w-sm">
            <p class="eyebrow">Sesi MyPadi</p>
            <h2 id="logout-title">Keluar dari MyPadi?</h2>
            <p class="dialog-copy" id="logout-description">Anda akan kembali ke halaman masuk.</p>
            <div class="dialog-actions">
                <button class="button button-secondary" type="button" data-cancel-logout data-dialog-initial-focus>Batal</button>
                <button class="button button-primary" type="button" data-confirm-logout>Ya, keluar</button>
            </div>
        </section>
    </div>

    <div class="upload-dialog" id="upload-dialog" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="upload-title" aria-describedby="upload-description" tabindex="-1">
        <section class="dialog-card">
            <button class="dialog-close" type="button" data-close-upload aria-label="Tutup dialog"><i class="icon" data-lucide="x" aria-hidden="true"></i></button>
            <p class="eyebrow">Uji layanan inferensi</p>
            <h2 id="upload-title">Coba klasifikasi daun</h2>
            <p class="dialog-copy" id="upload-description">Pilih foto daun untuk mengirim permintaan ke API prediksi yang sudah terpasang.</p>
            <form id="prediction-form">
                <label class="upload-zone" for="image-file">
                    <span class="upload-glyph"><i class="icon" data-lucide="upload" aria-hidden="true"></i></span>
                    <strong id="upload-prompt">Pilih foto daun padi</strong>
                    <span id="upload-filename">JPG, PNG, atau WEBP · maksimal 10 MB</span>
                    <input id="image-file" name="image" type="file" accept="image/jpeg,image/png,image/webp" required data-dialog-initial-focus>
                </label>
                <img class="image-preview" id="image-preview" alt="Pratinjau foto yang dipilih" hidden>
                <div class="prediction-feedback" id="prediction-feedback" aria-live="polite" hidden></div>
                <div class="dialog-actions">
                    <button class="button button-secondary" type="button" data-close-upload>Tutup</button>
                    <button class="button button-primary" id="predict-submit" type="submit" disabled>Analisis foto</button>
                </div>
            </form>
        </section>
    </div>

    <div class="detail-dialog" id="detail-dialog" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="detail-title" tabindex="-1">
        <section class="dialog-card">
            <button class="dialog-close" type="button" data-close-detail aria-label="Tutup rincian" data-dialog-initial-focus><i class="icon" data-lucide="x" aria-hidden="true"></i></button>
            <p class="eyebrow" id="detail-eyebrow">Rincian simulasi</p>
            <h2 id="detail-title">Rincian</h2>
            <div id="detail-content"></div>
            <div class="dialog-actions"><button class="button button-primary" type="button" data-close-detail>Tutup</button></div>
        </section>
    </div>
</body>
</html>
