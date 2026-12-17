import { Drawer, Modal } from 'flowbite';
import { renderIcons } from './icons.js';

let previouslyFocused = null;
let activeDialog = null;

let telegramRecords = window.myPadiAnalysisRecords ?? [];

const pageNames = {
    dashboard: 'Ringkasan',
    monitoring: 'Monitoring',
    statistics: 'Statistik',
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
const pieChart = document.querySelector('#disease-pie');
const pieLegend = document.querySelector('#pie-legend');
const pieChartContent = document.querySelector('#pie-chart-content');
const pieChartEmpty = document.querySelector('#pie-chart-empty');
const diseaseColumns = document.querySelector('#disease-columns');
const columnChartEmpty = document.querySelector('#column-chart-empty');
const statisticsForm = document.querySelector('#statistics-form');
const statisticsPeriod = document.querySelector('#statistics-period');
const statisticsFrom = document.querySelector('#statistics-from');
const statisticsTo = document.querySelector('#statistics-to');
const statisticsFormat = document.querySelector('#statistics-format');
const statisticsStatus = document.querySelector('#statistics-status');
const statisticsDownload = document.querySelector('#statistics-download');
const statisticsTrend = document.querySelector('#statistics-trend');
const trendEmpty = document.querySelector('#trend-empty');
const chartColors = ['#2d5a3b', '#7f946d', '#bd9561', '#89583b', '#6b8fa3', '#9f4438', '#536057'];
let statisticsRequest = null;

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

function renderStatistics(diseaseCounts = {}) {
    const entries = Object.entries(diseaseCounts)
        .map(([label, count]) => [label, Number(count)])
        .filter(([, count]) => Number.isFinite(count) && count > 0);
    const total = entries.reduce((sum, [, count]) => sum + count, 0);
    const hasData = total > 0;

    pieChartContent.hidden = !hasData;
    pieChartEmpty.hidden = hasData;
    diseaseColumns.hidden = !hasData;
    columnChartEmpty.hidden = hasData;
    pieChart.replaceChildren();
    pieLegend.replaceChildren();
    diseaseColumns.replaceChildren();
    if (!hasData) return;

    const center = 110;
    const radius = 96;
    let angle = -Math.PI / 2;
    entries.forEach(([label, count], index) => {
        const color = chartColors[index % chartColors.length];
        const share = count / total;
        const nextAngle = angle + share * Math.PI * 2;
        if (entries.length === 1) {
            const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            circle.setAttribute('cx', String(center));
            circle.setAttribute('cy', String(center));
            circle.setAttribute('r', String(radius));
            circle.setAttribute('fill', color);
            circle.appendChild(document.createElementNS('http://www.w3.org/2000/svg', 'title'));
            circle.firstChild.textContent = `${label}: ${count} analisis`;
            pieChart.append(circle);
        } else {
            const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            const startX = center + radius * Math.cos(angle);
            const startY = center + radius * Math.sin(angle);
            const endX = center + radius * Math.cos(nextAngle);
            const endY = center + radius * Math.sin(nextAngle);
            const largeArc = nextAngle - angle > Math.PI ? 1 : 0;
            path.setAttribute('d', `M ${center} ${center} L ${startX} ${startY} A ${radius} ${radius} 0 ${largeArc} 1 ${endX} ${endY} Z`);
            path.setAttribute('fill', color);
            path.setAttribute('stroke', '#ffffff');
            path.setAttribute('stroke-width', '2');
            const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
            title.textContent = `${label}: ${count} analisis (${(share * 100).toFixed(1)}%)`;
            path.append(title);
            pieChart.append(path);
        }
        angle = nextAngle;

        const item = document.createElement('div');
        item.className = 'chart-legend-item';
        const swatch = document.createElement('span');
        swatch.className = 'chart-swatch';
        swatch.style.backgroundColor = color;
        const name = document.createElement('span');
        name.className = 'chart-legend-name';
        name.textContent = label;
        const value = document.createElement('strong');
        value.textContent = `${count.toLocaleString('id-ID')} · ${(share * 100).toFixed(1)}%`;
        item.append(swatch, name, value);
        pieLegend.append(item);
    });

    const maxCount = Math.max(...entries.map(([, count]) => count));
    entries.forEach(([label, count], index) => {
        const row = document.createElement('div');
        row.className = 'column-item';
        row.setAttribute('role', 'listitem');
        row.title = `${label}: ${count} analisis`;
        const value = document.createElement('strong');
        value.className = 'column-value';
        value.textContent = count.toLocaleString('id-ID');
        const track = document.createElement('span');
        track.className = 'column-track';
        const fill = document.createElement('span');
        fill.className = 'column-fill';
        fill.style.height = `${Math.max((count / maxCount) * 100, 2)}%`;
        fill.style.backgroundColor = chartColors[index % chartColors.length];
        track.append(fill);
        const name = document.createElement('span');
        name.className = 'column-label';
        name.textContent = label;
        row.append(value, track, name);
        diseaseColumns.append(row);
    });
}

function renderTrend(buckets = []) {
    const active = buckets;
    const hasData = active.some((bucket) => Number(bucket.total) > 0);
    statisticsTrend.replaceChildren();
    trendEmpty.hidden = hasData;
    statisticsTrend.hidden = !hasData;
    if (!hasData) return;

    const svg = 'http://www.w3.org/2000/svg';
    const width = 900;
    const left = 28;
    const right = 18;
    const top = 24;
    const baseline = 184;
    const chartHeight = baseline - top;
    const max = Math.max(1, ...active.map((bucket) => Number(bucket.total)));
    const step = active.length === 1 ? 0 : (width - left - right) / (active.length - 1);
    const points = active.map((bucket, index) => ({
        bucket,
        x: active.length === 1 ? width / 2 : left + index * step,
        y: baseline - (Number(bucket.total) / max) * chartHeight,
    }));

    [0, 0.5, 1].forEach((fraction) => {
        const y = baseline - fraction * chartHeight;
        const line = document.createElementNS(svg, 'line');
        line.setAttribute('x1', String(left)); line.setAttribute('x2', String(width - right));
        line.setAttribute('y1', String(y)); line.setAttribute('y2', String(y));
        line.setAttribute('stroke', '#e1e7e1'); line.setAttribute('stroke-dasharray', '3 5');
        statisticsTrend.append(line);
        const label = document.createElementNS(svg, 'text');
        label.setAttribute('x', '2'); label.setAttribute('y', String(y + 4));
        label.setAttribute('fill', '#667168'); label.setAttribute('font-size', '11');
        label.textContent = Math.round(max * fraction).toLocaleString('id-ID');
        statisticsTrend.append(label);
    });

    const path = document.createElementNS(svg, 'polyline');
    path.setAttribute('points', points.map(({ x, y }) => `${x},${y}`).join(' '));
    path.setAttribute('fill', 'none'); path.setAttribute('stroke', '#2d5a3b');
    path.setAttribute('stroke-width', '3'); path.setAttribute('stroke-linecap', 'round');
    path.setAttribute('stroke-linejoin', 'round');
    statisticsTrend.append(path);

    points.forEach(({ bucket, x, y }, index) => {
        const point = document.createElementNS(svg, 'circle');
        point.setAttribute('cx', String(x)); point.setAttribute('cy', String(y));
        point.setAttribute('r', active.length > 45 ? '2.5' : '4');
        point.setAttribute('fill', '#2d5a3b');
        const title = document.createElementNS(svg, 'title');
        title.textContent = `${bucket.label}: ${Number(bucket.total).toLocaleString('id-ID')} analisis, ${Number(bucket.unique_users).toLocaleString('id-ID')} pengguna unik`;
        point.append(title); statisticsTrend.append(point);

        if (active.length <= 14 || index === 0 || index === active.length - 1 || index % Math.ceil(active.length / 8) === 0) {
            const label = document.createElementNS(svg, 'text');
            label.setAttribute('x', String(x)); label.setAttribute('y', '218');
            label.setAttribute('text-anchor', index === 0 ? 'start' : index === active.length - 1 ? 'end' : 'middle');
            label.setAttribute('fill', '#536057'); label.setAttribute('font-size', '11');
            label.textContent = bucket.short_label; statisticsTrend.append(label);
        }
    });
}

async function loadStatistics() {
    statisticsRequest?.abort();
    statisticsRequest = new AbortController();
    const query = new URLSearchParams({
        period: statisticsPeriod.value,
        from: statisticsFrom.value,
        to: statisticsTo.value,
    });
    statisticsStatus.textContent = 'Memuat statistik…';
    try {
        const response = await fetch(`${window.myPadiStatisticsDataUrl}?${query}`, {
            headers: { Accept: 'application/json' }, credentials: 'same-origin', cache: 'no-store', signal: statisticsRequest.signal,
        });
        const report = await response.json();
        if (!response.ok) throw new Error(Object.values(report.errors ?? {}).flat()[0] ?? 'Statistik gagal dimuat.');
        renderTrend(report.buckets);
        renderStatistics(report.disease_counts);
        document.querySelector('#statistics-range-caption').textContent = `${report.filters.from} — ${report.filters.to} · ${report.filters.period === 'daily' ? 'Harian' : report.filters.period === 'weekly' ? 'Mingguan' : 'Bulanan'}`;
        statisticsStatus.textContent = `Data diperbarui ${report.generated_at}.`;
    } catch (error) {
        if (error.name === 'AbortError') return;
        statisticsStatus.textContent = error.message || 'Statistik gagal dimuat.';
    }
}

statisticsForm.addEventListener('submit', (event) => {
    event.preventDefault();
    if (!statisticsForm.reportValidity() || !validStatisticsRange()) return;
    loadStatistics();
});

function validStatisticsRange() {
    const invalid = statisticsFrom.value > statisticsTo.value;
    statisticsTo.setCustomValidity(invalid ? 'Tanggal akhir harus sama atau setelah tanggal mulai.' : '');
    if (invalid) statisticsTo.reportValidity();
    return !invalid;
}

statisticsFrom.addEventListener('change', validStatisticsRange);
statisticsTo.addEventListener('change', validStatisticsRange);

statisticsPeriod.addEventListener('change', () => {
    const jakartaToday = new Intl.DateTimeFormat('en-CA', {
        timeZone: 'Asia/Jakarta', year: 'numeric', month: '2-digit', day: '2-digit',
    }).format(new Date());
    const to = new Date(`${jakartaToday}T00:00:00Z`);
    const from = new Date(to);
    if (statisticsPeriod.value === 'daily') from.setUTCDate(from.getUTCDate() - 29);
    else if (statisticsPeriod.value === 'weekly') {
        from.setUTCDate(from.getUTCDate() - ((from.getUTCDay() + 6) % 7) - 77);
    } else {
        from.setUTCDate(1);
        from.setUTCMonth(from.getUTCMonth() - 11);
    }
    statisticsFrom.value = from.toISOString().slice(0, 10);
    statisticsTo.value = to.toISOString().slice(0, 10);
    if (validStatisticsRange()) loadStatistics();
});

statisticsDownload.addEventListener('click', () => {
    if (!statisticsForm.reportValidity() || !validStatisticsRange()) return;
    const query = new URLSearchParams({
        period: statisticsPeriod.value,
        from: statisticsFrom.value,
        to: statisticsTo.value,
        format: statisticsFormat.value,
    });
    window.location.assign(`${window.myPadiStatisticsExportUrl}?${query}`);
});

renderStatistics(window.myPadiDiseaseCounts ?? {});
renderMonitoring();
loadStatistics();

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
window.setInterval(loadStatistics, 15000);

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

document.addEventListener('click', (event) => {
    const recordButton = event.target.closest('[data-record-id]');
    if (recordButton) {
        const record = telegramRecords.find((item) => String(item.id) === recordButton.dataset.recordId);
        if (record) showRecord(record);
        return;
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
