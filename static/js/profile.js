let currentOffset = 0;
const PAGE_SIZE = 5;

async function loadSessions(reset = false) {
    if (reset) {
        currentOffset = 0;
        document.getElementById('sessions').innerHTML = '';
    }

    const response = await fetch(`/api/history?offset=${currentOffset}&limit=${PAGE_SIZE}`);
    const data = await response.json();
    const runs = data.runs || [];
    const hasMore = data.has_more;

    const container = document.getElementById('sessions');

    if (runs.length === 0 && currentOffset === 0) {
        container.innerHTML = '<p>История пуста</p>';
        document.getElementById('load-more').style.display = 'none';
        return;
    }

    if (currentOffset === 0) {
        container.innerHTML = buildTableHeader();
    }

    const tbody = container.querySelector('tbody');
    runs.forEach(r => tbody.insertAdjacentHTML('beforeend', buildRow(r)));

    currentOffset += runs.length;
    document.getElementById('load-more').style.display = hasMore ? 'inline-block' : 'none';
}

function buildTableHeader() {
    return `
        <table>
            <thead>
                <tr>
                    <th>Дата</th><th>Метод</th><th>x1</th><th>x2</th>
                    <th>F</th><th>Действия</th>
                </tr>
            </thead>
            <tbody></tbody>
        </table>`;
}

function buildRow(r) {
    const date = r.created_at ? new Date(r.created_at).toLocaleString('ru-RU') : '—';
    const x1 = r.result_x1 != null ? r.result_x1.toFixed(2) : '—';
    const x2 = r.result_x2 != null ? r.result_x2.toFixed(2) : '—';
    const F  = r.result_F  != null ? r.result_F.toFixed(2)  : '—';
    return `
        <tr>
            <td>${date}</td>
            <td><span class="badge badge-${r.method}">${r.method}</span></td>
            <td>${x1}</td>
            <td>${x2}</td>
            <td>${F}</td>
            <td>
                <a href="/history/${r.id}">Открыть</a>
                <button onclick="loadRunToSession(${r.id})">В сессию</button>
                <button class="btn-danger" onclick="deleteRunById(${r.id})">Удалить</button>
            </td>
        </tr>`;
}

async function loadRunToSession(id) {
    const response = await fetch(`/api/history/${id}/load`, { method: 'POST' });
    const data = await response.json();
    sessionStorage.setItem('loadedRun', JSON.stringify(data));
    window.location.href = '/solve';
}

async function deleteRunById(id) {
    if (!confirm('Удалить эту запись?')) return;
    await fetch(`/api/history/${id}`, { method: 'DELETE' });
    loadSessions(true);
}

document.addEventListener('DOMContentLoaded', () => {
    loadSessions(true);
    document.getElementById('load-more').addEventListener('click', () => loadSessions(false));
});
