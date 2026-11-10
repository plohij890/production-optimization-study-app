const COMPARE_METHOD_LABELS = { grid: 'Метод сетки', hooke: 'Хук-Дживс', simplex: 'Симплекс' };

function selectedMethods() {
    return Array.from(document.querySelectorAll('.method-cb:checked')).map(item => item.value);
}

async function compare() {
    const methods = selectedMethods();
    if (methods.length === 0) {
        alert('Выберите хотя бы один метод для сравнения');
        return;
    }

    const coeffs = loadTaskCoeffs();
    if (!coeffs) {
        alert('Сначала задайте задачу на вкладке «Задача».');
        window.location.href = '/task';
        return;
    }

    const gridParams = { h: parseFloat(document.getElementById('grid-h').value) };
    const hookeParams = {
        x0: [
            parseFloat(document.getElementById('hooke-x0-1').value),
            parseFloat(document.getElementById('hooke-x0-2').value)
        ],
        h0: parseFloat(document.getElementById('hooke-h0').value),
        alpha: parseFloat(document.getElementById('hooke-alpha').value),
        eps: parseFloat(document.getElementById('hooke-eps').value)
    };

    try {
        const response = await fetch('/api/compare', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ coeffs, grid_params: gridParams, hooke_params: hookeParams, methods })
        });

        if (response.status !== 200) throw new Error('Ошибка API');
        const result = await response.json();

        renderComparePlot(result, 'plot');

        const order = ['grid', 'hooke', 'simplex'].filter(method => result[method]);
        if (order.length === 0) {
            document.getElementById('table').innerHTML = '<p>Ничего не посчитано.</p>';
            return;
        }

        const reference = result.comparison.reference;

        const rows = order.map(method => {
            const summary = result[method];
            const evaluations = summary.evaluations_kind
                ? `${summary.evaluations} (${summary.evaluations_kind})`
                : summary.evaluations;
            return `<tr>
                <td>${COMPARE_METHOD_LABELS[method] || method}</td>
                <td>${summary.x1.toFixed(2)}</td>
                <td>${summary.x2.toFixed(2)}</td>
                <td>${summary.F.toFixed(2)}</td>
                <td>${evaluations}</td>
                <td>${summary.time_ms.toFixed(2)}</td>
                <td>${(summary.F - reference.F).toFixed(2)}</td>
            </tr>`;
        }).join('');

        document.getElementById('table').innerHTML = `
            <table>
                <thead><tr>
                    <th>Метод</th><th>x1</th><th>x2</th><th>F</th>
                    <th>Вычислений</th><th>Время, ms</th><th>ΔF от точного решения</th>
                </tr></thead>
                <tbody>${rows}</tbody>
            </table>
        `;
    } catch (error) {
        console.error(error);
        alert('Ошибка сравнения: ' + error.message);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    renderTaskSummary(loadTaskCoeffs());
    const button = document.getElementById('compare-btn');
    if (button) button.addEventListener('click', compare);
});
