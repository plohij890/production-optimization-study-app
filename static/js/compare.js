// Названия методов на русском.
const METHOD_LABELS = { grid: 'Метод сетки', hooke: 'Хук-Дживс', simplex: 'Симплекс' };

function selectedMethods() {
    return Array.from(document.querySelectorAll('.method-cb:checked')).map(cb => cb.value);
}

async function compare() {
    const methods = selectedMethods();
    if (methods.length === 0) {
        alert('Выберите хотя бы один метод для сравнения');
        return;
    }

    const coeffs = {
        c1: parseFloat(document.getElementById('c1').value),
        c2: parseFloat(document.getElementById('c2').value)
    };
    const grid_params = { h: parseFloat(document.getElementById('grid-h').value) };
    const hooke_params = {
        x0: [parseFloat(document.getElementById('hooke-x0-1').value), parseFloat(document.getElementById('hooke-x0-2').value)],
        h0: parseFloat(document.getElementById('hooke-h0').value),
        alpha: parseFloat(document.getElementById('hooke-alpha').value),
        eps: parseFloat(document.getElementById('hooke-eps').value)
    };
    // Симплекс-методу дополнительные параметры не нужны.
    const simplex_params = {};

    try {
        const response = await fetch('/api/compare', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ coeffs, grid_params, hooke_params, simplex_params, methods })
        });

        if (response.status !== 200) throw new Error("Ошибка API");
        const result = await response.json();

        if (typeof renderComparePlot !== 'function') {
            console.error('renderComparePlot не определена — проверь, подключён ли plot_compare.js в compare.html');
            return;
        }
        renderComparePlot(result, 'plot');

        // Показываем только те методы, которые вернул сервер.
        const order = ['grid', 'hooke', 'simplex'].filter(m => result[m]);
        if (order.length === 0) {
            document.getElementById('table').innerHTML = '<p>Ничего не посчитано.</p>';
            return;
        }

        const refF = (result.comparison && result.comparison.reference)
            ? result.comparison.reference.F : 1400;

        const rows = order.map(m => {
            const r = result[m];
            return `<tr>
                <td>${METHOD_LABELS[m]}</td>
                <td>${r.x1.toFixed(2)}</td>
                <td>${r.x2.toFixed(2)}</td>
                <td>${r.F.toFixed(2)}</td>
                <td>${r.evaluations}</td>
                <td>${r.time_ms.toFixed(2)}</td>
                <td>${(r.F - refF).toFixed(2)}</td>
            </tr>`;
        }).join('');

        document.getElementById('table').innerHTML = `
            <table>
                <thead><tr><th>Метод</th><th>x1</th><th>x2</th><th>F</th><th>Вычислений</th><th>Время, ms</th><th>ΔF от эталона</th></tr></thead>
                <tbody>${rows}</tbody>
            </table>`;
    } catch (e) {
        console.error(e);
        alert("Ошибка сравнения: " + e.message);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const btn = document.getElementById('compare-btn');
    if (btn) btn.addEventListener('click', compare);
});
