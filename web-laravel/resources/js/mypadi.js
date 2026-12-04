import { Drawer, Modal } from 'flowbite';
import { renderIcons } from './icons.js';

let previouslyFocused = null;
let activeDialog = null;

const demoRecords = [
    { id: 'MP-1042', label: 'Sehat', confidence: 96.4, status: 'complete', date: '28 Nov 2026', time: '09.42', user: '@petani01', color: 'healthy' },
    { id: 'MP-1041', label: 'Blas daun', confidence: 88.1, status: 'review', date: '28 Nov 2026', time: '08.18', user: '@sawahhijau', color: 'blast' },
    { id: 'MP-1040', label: 'Bercak cokelat', confidence: 72.6, status: 'review', date: '27 Nov 2026', time: '16.03', user: '@petani03', color: 'brown' },
    { id: 'MP-1039', label: 'Hawar daun bakteri', confidence: 91.7, status: 'complete', date: '27 Nov 2026', time: '12.41', user: '@padiutama', color: 'blight' },
];

const targetClasses = [
    { name: 'Sehat', kind: 'Kelas sehat', color: '#244e3a', number: '01', icon: 'leaf' },
    { name: 'Blas daun', kind: 'Kelas penyakit', color: '#183d2b', number: '02', icon: 'activity' },
    { name: 'Hawar daun bakteri', kind: 'Kelas penyakit', color: '#a3bfa8', number: '03', icon: 'droplets' },
    { name: 'Bercak cokelat', kind: 'Kelas penyakit', color: '#78847b', number: '04', icon: 'circle-alert' },
];

const pageNames = {
    dashboard: 'Ringkasan',
    monitoring: 'Monitoring',
    diseases: 'Informasi penyakit',
};

const navButtons = [...document.querySelectorAll('[data-page]')];
const pageViews = [...document.querySelectorAll('[data-view]')];
const sidebar = document.querySelector('#sidebar');
const menuToggle = document.querySelector('#menu-toggle');
const logoutForm = document.querySelector('[data-logout-form]');
const logoutConfirmation = document.querySelector('#logout-confirmation');
const sidebarDrawer = new Drawer(sidebar, {
    placement: 'left',
    backdrop: true,
    bodyScrolling: false,
    backdropClasses: 'fixed inset-0 z-30 bg-stone-950/35',
    onShow: () => menuToggle.setAttribute('aria-expanded', 'true'),
    onHide: () => menuToggle.setAttribute('aria-expanded', 'false'),
}, { id: 'sidebar', override: true });

const logoutConfirmationModal = new Modal(logoutConfirmation, {
    backdrop: 'static',
    closable: true,
    backdropClasses: 'fixed inset-0 z-40 bg-stone-950/35',
    onShow: () => {
        previouslyFocused = document.activeElement;
        activeDialog = logoutConfirmation;
        requestAnimationFrame(() => logoutConfirmation.querySelector('[data-cancel-logout]')?.focus());
    },
    onHide: () => {
        activeDialog = null;
        if (previouslyFocused instanceof HTMLElement) previouslyFocused.focus();
    },
}, { id: 'logout-confirmation', override: true });

logoutForm?.addEventListener('submit', (event) => {
    if (logoutForm.dataset.confirmed === 'true') return;

    event.preventDefault();
    logoutConfirmationModal.show();
});

document.querySelector('[data-cancel-logout]')?.addEventListener('click', () => {
    logoutConfirmationModal.hide();
});

document.querySelector('[data-confirm-logout]')?.addEventListener('click', () => {
    logoutConfirmationModal.hide();
    if (!logoutForm) return;

    logoutForm.dataset.confirmed = 'true';
    logoutForm.requestSubmit();
});

function openPage(page) {
    if (!pageNames[page]) return;

    pageViews.forEach((view) => {
        const active = view.dataset.view === page;
        view.hidden = !active;
        view.classList.toggle('is-visible', active);
    });
    navButtons.forEach((button) => {
        const active = button.dataset.page === page;
        button.classList.toggle('is-active', active);
        if (active) button.setAttribute('aria-current', 'page');
        else button.removeAttribute('aria-current');
    });
    document.querySelector('#current-crumb').textContent = pageNames[page];
    history.replaceState(null, '', `#${page}`);
    sidebarDrawer.hide();
}

navButtons.forEach((button) => button.addEventListener('click', () => openPage(button.dataset.page)));
document.querySelectorAll('[data-page-link]').forEach((link) => {
    link.addEventListener('click', (event) => {
        event.preventDefault();
        openPage(link.dataset.pageLink);
    });
});

menuToggle.addEventListener('click', () => sidebarDrawer.toggle());

document.querySelector('#today-date').textContent = new Intl.DateTimeFormat('id-ID', {
    day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Jakarta',
}).format(new Date());

function thumbnail(record) {
    return `<span class="thumb-placeholder ${record.color}" role="img" aria-label="Pratinjau foto simulasi"><i data-lucide="image" aria-hidden="true"></i></span>`;
}

function rowMarkup(record) {
    const statusLabel = record.status === 'review' ? 'Perlu ditinjau' : 'Selesai';
    const confidence = `${record.confidence.toFixed(1)}%`;
    return `<tr>
        <td>${thumbnail(record)}</td>
        <td class="result-name">${record.label}</td>
        <td class="confidence">${confidence}</td>
        <td><span class="status-tag ${record.status}">${statusLabel}</span></td>
        <td>${record.date}<br><span class="table-subtext">${record.time} WIB</span></td>
        <td><button class="row-action" type="button" data-record-id="${record.id}">Rincian</button></td>
    </tr>`;
}

const recentRows = document.querySelector('#recent-rows');
recentRows.innerHTML = demoRecords.slice(0, 3).map(rowMarkup).join('');
renderIcons(recentRows);

const monitoringRows = document.querySelector('#monitoring-rows');
const searchInput = document.querySelector('#record-search');
const statusFilter = document.querySelector('#status-filter');
const rowCount = document.querySelector('#row-count');
const filterEmpty = document.querySelector('#filter-empty');

function renderMonitoring() {
    const query = searchInput.value.trim().toLocaleLowerCase('id-ID');
    const status = statusFilter.value;
    const visibleRecords = demoRecords.filter((record) => {
        const matchesText = `${record.id} ${record.label} ${record.user}`.toLocaleLowerCase('id-ID').includes(query);
        const matchesStatus = status === 'all' || record.status === status;
        return matchesText && matchesStatus;
    });

    monitoringRows.innerHTML = visibleRecords.map(rowMarkup).join('');
    renderIcons(monitoringRows);
    rowCount.textContent = `${visibleRecords.length} dari ${demoRecords.length} contoh`;
    filterEmpty.hidden = visibleRecords.length > 0;
}

searchInput.addEventListener('input', renderMonitoring);
statusFilter.addEventListener('change', renderMonitoring);
renderMonitoring();

const diseaseGrid = document.querySelector('#disease-grid');
diseaseGrid.innerHTML = targetClasses.map((item) => `
    <article class="disease-card" style="--disease-color:${item.color}">
        <div class="disease-card-head">
            <span class="disease-number">Kelas ${item.number}</span>
            <span class="disease-status">${item.kind}</span>
        </div>
        <span class="disease-icon"><i data-lucide="${item.icon}" aria-hidden="true"></i></span>
        <h2>${item.name}</h2>
        <p>Rincian referensi belum dimasukkan ke prototype.</p>
        <button class="text-link" type="button" data-disease="${item.number}">Lihat rincian <i data-lucide="arrow-up-right" aria-hidden="true"></i></button>
    </article>`).join('');
renderIcons(diseaseGrid);

const detailDialog = document.querySelector('#detail-dialog');
const detailTitle = document.querySelector('#detail-title');
const detailEyebrow = document.querySelector('#detail-eyebrow');
const detailContent = document.querySelector('#detail-content');
const uploadDialog = document.querySelector('#upload-dialog');
const dialogBackdropClasses = 'fixed inset-0 z-40 bg-stone-950/35';

function makeModal(element, onShow = () => {}) {
    return new Modal(element, {
        backdrop: 'dynamic',
        closable: true,
        backdropClasses: dialogBackdropClasses,
        onShow: () => {
            previouslyFocused = document.activeElement;
            activeDialog = element;
            onShow();
            requestAnimationFrame(() => {
                const initialFocus = element.querySelector('[data-dialog-initial-focus]');
                if (initialFocus) initialFocus.focus();
                else element.focus();
            });
        },
        onHide: () => {
            activeDialog = null;
            if (previouslyFocused instanceof HTMLElement) previouslyFocused.focus();
        },
    }, { id: element.id, override: true });
}

const detailModal = makeModal(detailDialog);
const uploadModal = makeModal(uploadDialog);

function showDialog(modal) {
    modal.show();
}

function hideDialog(modal) {
    modal.hide();
}

function showRecord(record) {
    detailEyebrow.textContent = 'Rincian data simulasi';
    detailTitle.textContent = record.label;
    detailContent.innerHTML = `
        <div class="detail-facts">
            <div class="detail-fact"><span>ID contoh</span><strong>${record.id}</strong></div>
            <div class="detail-fact"><span>Tingkat keyakinan</span><strong>${record.confidence.toFixed(1)}%</strong></div>
            <div class="detail-fact"><span>Pengguna Telegram</span><strong>${record.user}</strong></div>
            <div class="detail-fact"><span>Waktu deteksi</span><strong>${record.date}, ${record.time} WIB</strong></div>
        </div>
        <p class="detail-note">Baris ini hanya contoh tampilan, bukan hasil deteksi yang tersimpan.</p>`;
    showDialog(detailModal);
}

function showDisease(item) {
    detailEyebrow.textContent = item.kind;
    detailTitle.textContent = item.name;
    detailContent.innerHTML = `
        <div class="detail-facts">
            <div class="detail-fact"><span>Ruang lingkup</span><strong>Kelas target model</strong></div>
            <div class="detail-fact"><span>Referensi</span><strong>Belum tersedia</strong></div>
        </div>
        <p class="detail-note">Deskripsi gejala, penyebab, dan penanganan belum tersambung ke data penyakit aplikasi.</p>`;
    renderIcons(detailContent);
    showDialog(detailModal);
}

document.addEventListener('click', (event) => {
    const recordButton = event.target.closest('[data-record-id]');
    if (recordButton) {
        const record = demoRecords.find((item) => item.id === recordButton.dataset.recordId);
        if (record) showRecord(record);
        return;
    }
    const diseaseButton = event.target.closest('[data-disease]');
    if (diseaseButton) {
        const item = targetClasses.find((disease) => disease.number === diseaseButton.dataset.disease);
        if (item) showDisease(item);
    }
});

document.querySelectorAll('[data-close-detail]').forEach((button) => {
    button.addEventListener('click', () => hideDialog(detailModal));
});

const predictionForm = document.querySelector('#prediction-form');
const imageInput = document.querySelector('#image-file');
const uploadFilename = document.querySelector('#upload-filename');
const uploadPrompt = document.querySelector('#upload-prompt');
const imagePreview = document.querySelector('#image-preview');
const predictionFeedback = document.querySelector('#prediction-feedback');
const predictSubmit = document.querySelector('#predict-submit');
let previewUrl = null;

function showPredictionMessage(message, isError = false, title = '') {
    predictionFeedback.hidden = false;
    predictionFeedback.classList.toggle('is-error', isError);
    predictionFeedback.replaceChildren();
    if (title) {
        const heading = document.createElement('strong');
        heading.textContent = title;
        predictionFeedback.append(heading);
    }
    const body = document.createElement('span');
    body.textContent = message;
    predictionFeedback.append(body);
}

function openUpload() {
    predictionForm.reset();
    predictSubmit.disabled = true;
    predictionFeedback.hidden = true;
    imagePreview.hidden = true;
    uploadPrompt.textContent = 'Pilih foto daun padi';
    uploadFilename.textContent = 'JPG, PNG, atau WEBP · maksimal 10 MB';
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
    showDialog(uploadModal);
}

document.querySelectorAll('[data-open-upload]').forEach((button) => button.addEventListener('click', openUpload));
document.querySelectorAll('[data-close-upload]').forEach((button) => {
    button.addEventListener('click', () => hideDialog(uploadModal));
});

imageInput.addEventListener('change', () => {
    const file = imageInput.files?.[0];
    predictionFeedback.hidden = true;
    predictSubmit.disabled = true;
    imagePreview.hidden = true;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
    if (!file) return;

    const acceptedTypes = ['image/jpeg', 'image/png', 'image/webp'];
    if (!acceptedTypes.includes(file.type)) {
        showPredictionMessage('Pilih file JPG, PNG, atau WEBP.', true);
        return;
    }
    if (file.size > 10 * 1024 * 1024) {
        showPredictionMessage('Ukuran file melebihi batas 10 MB.', true);
        return;
    }

    uploadPrompt.textContent = 'Foto siap dianalisis';
    uploadFilename.textContent = `${file.name} · ${(file.size / (1024 * 1024)).toFixed(1)} MB`;
    previewUrl = URL.createObjectURL(file);
    imagePreview.src = previewUrl;
    imagePreview.hidden = false;
    predictSubmit.disabled = false;
});

predictionForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!imageInput.files?.[0]) return;

    predictSubmit.disabled = true;
    predictSubmit.textContent = 'Mengirim foto...';
    showPredictionMessage('Foto sedang dikirim ke layanan klasifikasi.');
    try {
        const response = await fetch('/api/predict', {
            method: 'POST',
            headers: { Accept: 'application/json' },
            body: new FormData(predictionForm),
        });
        const payload = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(payload.message || payload.detail || 'Permintaan prediksi gagal.');

        const confidence = Number(payload.confidence);
        const formattedConfidence = Number.isFinite(confidence) ? `${(confidence * 100).toFixed(1)}%` : 'Tidak tersedia';
        predictionFeedback.classList.remove('is-error');
        predictionFeedback.replaceChildren();
        const heading = document.createElement('strong');
        heading.textContent = payload.label || 'Hasil diterima';
        const result = document.createElement('span');
        result.textContent = `Tingkat keyakinan model: ${formattedConfidence}`;
        const note = document.createElement('small');
        note.textContent = 'Hasil klasifikasi model merupakan informasi awal untuk ditinjau.';
        predictionFeedback.append(heading, result, note);
        predictionFeedback.hidden = false;
    } catch (error) {
        showPredictionMessage(error instanceof Error ? error.message : 'Layanan prediksi belum dapat dihubungi.', true, 'Prediksi belum berhasil');
    } finally {
        predictSubmit.disabled = false;
        predictSubmit.textContent = 'Analisis foto';
    }
});

document.addEventListener('keydown', (event) => {
    if (event.key === 'Tab' && activeDialog) {
        const focusable = [...activeDialog.querySelectorAll('button:not(:disabled), input:not(:disabled), select:not(:disabled), [tabindex="0"]')]
            .filter((element) => element.offsetParent !== null);
        if (focusable.length === 0) {
            event.preventDefault();
            activeDialog.focus();
            return;
        }
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    }
});

const initialPage = window.location.hash.slice(1);
if (pageNames[initialPage]) openPage(initialPage);
