import { Drawer, Modal } from 'flowbite';
import { renderIcons } from './icons.js';

let previouslyFocused = null;
let activeDialog = null;

let telegramRecords = window.myPadiAnalysisRecords ?? [];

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

const recentRows = document.querySelector("#recent-rows");
const recentEmpty = document.querySelector("#recent-empty");
const monitoringRows = document.querySelector("#monitoring-rows");
const searchInput = document.querySelector("#record-search");
const rowCount = document.querySelector("#row-count");
const filterEmpty = document.querySelector("#filter-empty");

function rowMarkup(record) {
    const row = document.createElement("tr");
    const disease = document.createElement("td");
    disease.className = "result-name";
    disease.textContent = record.label;

    const diseaseDetail = document.createElement("td");
    diseaseDetail.textContent = diseaseSummary(record.report_text);

    const user = document.createElement("td");
    user.textContent = record.user;

    const timestamp = document.createElement("td");
    timestamp.textContent = record.date + " · " + record.time + " WIB";

    const action = document.createElement("td");
    const button = document.createElement("button");
    button.className = "row-action";
    button.type = "button";
    button.dataset.recordId = String(record.id);
    button.textContent = "Rincian";
    action.append(button);
    row.append(disease, diseaseDetail, user, timestamp, action);
    return row.outerHTML;
}

function diseaseSummary(reportText = '') {
    const match = reportText.match(/(?:^|\n)\s*Penjelasan\s*:\s*([\s\S]*?)(?=\n\s*(?:Gejala|Saran|Cara Penanganan)\s*:|$)/i);
    const summary = (match?.[1] || reportText)
        .replace(/^Nama penyakit\s*:\s*[^\n]+\n*/i, '')
        .replace(/^[\s•-]+|[\s•-]+$/g, '')
        .replace(/\s+/g, ' ')
        .trim();
    return summary || 'Detail penyakit tidak tersedia.';
}

function renderMonitoring() {
    const query = searchInput.value.trim().toLocaleLowerCase("id-ID");
    const visibleRecords = telegramRecords.filter((record) => (
        String(record.id) + " " + record.label + " " + record.user
    ).toLocaleLowerCase("id-ID").includes(query));

    monitoringRows.innerHTML = visibleRecords.map(rowMarkup).join("");
    renderIcons(monitoringRows);
    rowCount.textContent = visibleRecords.length + " dari " + telegramRecords.length + " analisis";
    filterEmpty.hidden = visibleRecords.length > 0;
    const emptyTitle = filterEmpty.querySelector('strong');
    const emptyMessage = filterEmpty.querySelector('p');
    if (telegramRecords.length === 0) {
        emptyTitle.textContent = 'Belum ada hasil analisis Telegram';
        emptyMessage.textContent = 'Riwayat akan muncul setelah bot berhasil menyimpan analisis ke database.';
    } else {
        emptyTitle.textContent = 'Tidak ada hasil yang cocok';
        emptyMessage.textContent = 'Coba kata kunci yang berbeda.';
    }
}

searchInput.addEventListener("input", renderMonitoring);
function renderRecords(records) {
    telegramRecords = records;
    recentRows.innerHTML = telegramRecords.slice(0, 3).map(rowMarkup).join("");
    recentEmpty.hidden = telegramRecords.length > 0;
    renderIcons(recentRows);
    renderMonitoring();
}

function updateStats(stats) {
    document.querySelectorAll('[data-stat]').forEach((element) => {
        const value = stats[element.dataset.stat];
        if (Number.isFinite(Number(value))) {
            element.textContent = Number(value).toLocaleString('id-ID');
        }
    });
}

renderMonitoring();

async function refreshDashboardData() {
    try {
        const response = await fetch(window.myPadiDashboardDataUrl, {
            headers: { Accept: 'application/json' },
            credentials: 'same-origin',
            cache: 'no-store',
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const snapshot = await response.json();
        renderRecords(snapshot.records ?? []);
        updateStats(snapshot.stats ?? {});
    } catch (error) {
        console.warn('Riwayat Telegram belum berhasil diperbarui.', error);
    }
}

refreshDashboardData();
window.setInterval(refreshDashboardData, 5000);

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

function showDialog(modal) {
    modal.show();
}

function hideDialog(modal) {
    modal.hide();
}

function showRecord(record) {
    detailEyebrow.textContent = "Analisis melalui Telegram";
    detailTitle.textContent = record.label;
    detailContent.replaceChildren();

    const facts = document.createElement("div");
    facts.className = "detail-facts";
    const factItems = [
        ["ID analisis", String(record.id)],
        ["Pengguna Telegram", record.user],
        ["Waktu analisis", record.date + " " + record.time + " WIB"],
    ];
    factItems.forEach(([label, value]) => {
        const fact = document.createElement("div");
        fact.className = "detail-fact";
        const term = document.createElement("span");
        term.textContent = label;
        const detail = document.createElement("strong");
        detail.textContent = value;
        fact.append(term, detail);
        facts.append(fact);
    });

    detailContent.append(facts);
    const sections = parseDiseaseSections(record.report_text || '');
    if (sections.length === 0) {
        const report = document.createElement("p");
        report.className = "detail-note";
        report.textContent = "Rincian penyakit tidak tersedia pada hasil Telegram ini.";
        detailContent.append(report);
    } else {
        sections.forEach(({ title, body }) => {
            const section = document.createElement("section");
            section.className = "detail-note";
            const heading = document.createElement("strong");
            heading.textContent = title;
            const text = document.createElement("p");
            text.style.whiteSpace = "pre-line";
            text.textContent = body;
            section.append(heading, text);
            detailContent.append(section);
        });
    }
    showDialog(detailModal);
}

function parseDiseaseSections(reportText) {
    const sectionNames = ['Penjelasan', 'Gejala', 'Saran', 'Cara Penanganan'];
    const matcher = new RegExp(`(?:^|\\n)\\s*(${sectionNames.join('|')})\\s*:\\s*`, 'gi');
    const matches = [...reportText.matchAll(matcher)];
    if (matches.length === 0) {
        const text = reportText.replace(/^Nama penyakit\s*:\s*[^\n]+\n*/i, '').trim();
        return text ? [{ title: 'Detail analisis', body: text }] : [];
    }

    return matches.map((match, index) => {
        const start = match.index + match[0].length;
        const end = matches[index + 1]?.index ?? reportText.length;
        return {
            title: match[1],
            body: reportText.slice(start, end).trim(),
        };
    }).filter((section) => section.body);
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
        const record = telegramRecords.find((item) => String(item.id) === recordButton.dataset.recordId);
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
