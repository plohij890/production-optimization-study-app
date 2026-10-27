function methodLabel(method) {
    const names = {
        grid: 'Метод сетки',
        hooke: 'Хук-Дживс',
        simplex: 'Симплекс'
    };
    return names[method] || method;
}

async function loadHistory() {
    try {
        const response = await fetch('/api/history');
        const data = await response.json();
        const runs = data.runs || [];
        const container = document.getElementById('history');
        if (!container) return;

        if (runs.length === 0) {
            container.innerHTML = '<p>История пуста</p>';
            return;
        }

        let html = `
            <table>
                <thead>
                    <tr>
                        <th>Дата</th><th>Метод</th><th>x1</th><th>x2</th>
                        <th>F</th><th>Время, ms</th><th>Действия</th>
                    </tr>
                </thead>
                <tbody>`;

        runs.forEach(r => {
            const date = r.created_at 
                ? new Date(r.created_at).toLocaleString('ru-RU') 
                : '—';
            const x1 = r.result_x1 != null ? r.result_x1.toFixed(2) : '—';
            const x2 = r.result_x2 != null ? r.result_x2.toFixed(2) : '—';
            const F  = r.result_F  != null ? r.result_F.toFixed(2)  : '—';
            const t  = r.time_ms   != null ? r.time_ms.toFixed(2)   : '—';

            html += `
                <tr>
                    <td>${date}</td>
                    <td>${methodLabel(r.method)}</td>
                    <td>${x1}</td>
                    <td>${x2}</td>
                    <td>${F}</td>
                    <td>${t}</td>
                    <td>
                        <a href="/history/${r.id}">Открыть</a>
                        <button onclick="loadRunToSession(${r.id})">В сессию</button>
                        <button onclick="deleteRunById(${r.id})">Удалить</button>
                    </td>
                </tr>`;
        });

        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (e) {
        console.error(e);
        alert("Ошибка загрузки истории");
    }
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
    loadHistory();
}

document.addEventListener('DOMContentLoaded', loadHistory);