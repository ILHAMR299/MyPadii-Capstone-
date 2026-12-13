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
    <script>
        window.myPadiAnalysisRecords = {{ Illuminate\Support\Js::from($analysisRecords) }};
        window.myPadiDashboardDataUrl = {{ Illuminate\Support\Js::from(route('dashboard.data')) }};
    </script>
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
                    <span class="note-kicker">Sumber riwayat</span>
                    <p>Hasil analisis yang dikirim melalui chatbot Telegram.</p>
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
                <div class="topbar-meta"><span class="demo-indicator"><i></i> Data Telegram</span><span class="topbar-date" id="today-date"></span></div>
            </header>

            <div class="page-content">
                <section class="page-view is-visible" data-view="dashboard" aria-labelledby="dashboard-title">
                    <div class="page-heading heading-with-action">
                        <div>
                            <p class="eyebrow">Pantau kondisi tanaman</p>
                            <h1 id="dashboard-title">Ringkasan monitoring</h1>
                            <p class="page-lede">Lihat hasil identifikasi daun padi dan aktivitas terbaru.</p>
                        </div>
                    </div>

                    <div class="metric-grid" aria-label="Ringkasan riwayat Telegram">
                        <article class="metric-card metric-primary">
                            <div class="metric-top"><span>Total analisis</span></div>
                            <strong class="metric-value" data-stat="total">{{ number_format($stats['total'], 0, ',', '.') }}</strong>
                            <span class="metric-caption">tersimpan di MySQL</span>
                        </article>
                        <article class="metric-card">
                            <div class="metric-top"><span>Analisis hari ini</span></div>
                            <strong class="metric-value" data-stat="today">{{ number_format($stats['today'], 0, ',', '.') }}</strong>
                            <span class="metric-caption">waktu Asia/Jakarta</span>
                        </article>
                        <article class="metric-card">
                            <div class="metric-top"><span>Pengguna Telegram</span></div>
                            <strong class="metric-value" data-stat="telegram_users">{{ number_format($stats['telegram_users'], 0, ',', '.') }}</strong>
                            <span class="metric-caption">pengguna unik</span>
                        </article>
                        <article class="metric-card metric-classes">
                            <div class="metric-top"><span>Hasil berbeda</span></div>
                            <strong class="metric-value" data-stat="disease_types">{{ number_format($stats['disease_types'], 0, ',', '.') }}</strong>
                            <span class="metric-caption">kelas penyakit tercatat</span>
                        </article>
                    </div>

                    <section class="panel recent-panel" aria-labelledby="recent-title">
                            <div class="panel-heading recent-heading">
                            <div><p class="eyebrow">Aktivitas Telegram</p><h2 id="recent-title">Deteksi terbaru</h2></div>
                            <button class="button button-secondary" type="button" data-page-link="monitoring">Lihat semua</button>
                        </div>
                        <div class="table-wrap">
                            <table class="data-table">
                                <thead><tr><th>Hasil klasifikasi</th><th>Detail penyakit</th><th>Pengguna Telegram</th><th>Waktu</th><th><span class="sr-only">Aksi</span></th></tr></thead>
                                <tbody id="recent-rows">
                                    @foreach($analysisRecords->take(3) as $record)
                                        <tr>
                                            <td class="result-name">{{ $record['label'] }}</td>
                                            <td>{{ \Illuminate\Support\Str::limit($record['report_text'], 120) }}</td>
                                            <td>{{ $record['user'] }}</td>
                                            <td>{{ $record['date'] }} · {{ $record['time'] }} WIB</td>
                                            <td><button class="row-action" type="button" data-record-id="{{ $record['id'] }}">Rincian</button></td>
                                        </tr>
                                    @endforeach
                                </tbody>
                            </table>
                        </div>
                        <div class="empty-state" id="recent-empty" @if($analysisRecords->isNotEmpty()) hidden @endif>
                            <i class="empty-icon" data-lucide="database" aria-hidden="true"></i>
                            <strong>Belum ada hasil tersimpan</strong>
                            <p>Analisis klasifikasi dari Telegram akan muncul setelah berhasil tersimpan.</p>
                        </div>
                    </section>
                </section>

                <section class="page-view" data-view="monitoring" aria-labelledby="monitoring-title" hidden>
                    <div class="page-heading">
                        <p class="eyebrow">Catatan identifikasi</p>
                        <h1 id="monitoring-title">Monitoring deteksi</h1>
                        <p class="page-lede">Telusuri hasil klasifikasi daun padi yang diterima sistem.</p>
                    </div>
                    <section class="panel table-panel" aria-label="Riwayat deteksi">
                        <div class="filter-bar">
                            <label class="search-field"><i class="search-icon" data-lucide="search" aria-hidden="true"></i><span class="sr-only">Cari hasil deteksi atau pengguna</span><input id="record-search" type="search" placeholder="Cari hasil" autocomplete="off"></label>
                            <span class="row-count" id="row-count" aria-live="polite"></span>
                        </div>
                        <div class="table-wrap">
                            <table class="data-table monitoring-table">
                            <thead><tr><th>Hasil klasifikasi</th><th>Detail penyakit</th><th>Pengguna Telegram</th><th>Waktu deteksi</th><th><span class="sr-only">Aksi</span></th></tr></thead>
                                <tbody id="monitoring-rows">
                                    @foreach($analysisRecords as $record)
                                        <tr>
                                            <td class="result-name">{{ $record['label'] }}</td>
                                            <td>{{ \Illuminate\Support\Str::limit($record['report_text'], 120) }}</td>
                                            <td>{{ $record['user'] }}</td>
                                            <td>{{ $record['date'] }} · {{ $record['time'] }} WIB</td>
                                            <td><button class="row-action" type="button" data-record-id="{{ $record['id'] }}">Rincian</button></td>
                                        </tr>
                                    @endforeach
                                </tbody>
                            </table>
                        </div>
                        <div class="empty-state" id="filter-empty" @if($analysisRecords->isNotEmpty()) hidden @endif>
                            <i class="empty-icon" data-lucide="search" aria-hidden="true"></i>
                            <strong>Belum ada hasil analisis Telegram</strong>
                            <p>Riwayat akan muncul setelah bot berhasil menyimpan analisis ke database.</p>
                        </div>
                        <div class="table-footer"><span>Riwayat dari chatbot Telegram</span><span><span data-stat="total">{{ number_format($stats['total'], 0, ',', '.') }}</span> analisis tersimpan</span></div>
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

    <div class="detail-dialog" id="detail-dialog" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="detail-title" tabindex="-1">
        <section class="dialog-card">
            <button class="dialog-close" type="button" data-close-detail aria-label="Tutup rincian" data-dialog-initial-focus><i class="icon" data-lucide="x" aria-hidden="true"></i></button>
            <p class="eyebrow" id="detail-eyebrow">Rincian Telegram</p>
            <h2 id="detail-title">Rincian</h2>
            <div id="detail-content"></div>
            <div class="dialog-actions"><button class="button button-primary" type="button" data-close-detail>Tutup</button></div>
        </section>
    </div>
</body>
</html>
