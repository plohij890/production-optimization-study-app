document.addEventListener('DOMContentLoaded', () => {
    const deltaEquip = document.getElementById('delta-equip');
    const deltaIncome = document.getElementById('delta-income');
    const methodSelect = document.getElementById('method');
    const gridParams = document.getElementById('grid-params');
    const hookeParams = document.getElementById('hooke-params');
    const calcBtn = document.getElementById('calc-btn');
    const costInput = document.getElementById('modernization-cost');

    deltaEquip.addEventListener('input', event => {
        document.getElementById('delta-equip-label').textContent = event.target.value + '%';
    });

    deltaIncome.addEventListener('input', event => {
        document.getElementById('delta-income-label').textContent = event.target.value + '%';
    });

    methodSelect.addEventListener('change', event => {
        const value = event.target.value;
        gridParams.style.display = value === 'grid' ? 'block' : 'none';
        hookeParams.style.display = value === 'hooke' ? 'block' : 'none';
    });

    calcBtn.addEventListener('click', async () => {
        const coeffs = typeof loadTaskCoeffs === 'function' ? loadTaskCoeffs() : null;
        if (!coeffs) {
            alert('Сначала задайте задачу на вкладке «Задача».');
            window.location.href = '/task';
            return;
        }

        const method = methodSelect.value;
        const cost = parseFloat(costInput.value);
        const payload = {
            method,
            coeffs,
            delta_equip: parseFloat(deltaEquip.value),
            delta_income: parseFloat(deltaIncome.value),
            grid_params: { h: parseFloat(document.getElementById('h').value) },
            hooke_params: {
                x0: [
                    parseFloat(document.getElementById('x1_0').value),
                    parseFloat(document.getElementById('x2_0').value)
                ],
                h0: 100,
                alpha: 0.5,
                eps: 0.001
            },
            modernization_cost: Number.isFinite(cost) && cost > 0 ? cost : null
        };

        try {
            const response = await fetch('/api/sensitivity', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await response.json();

            if (!response.ok) {
                alert('Ошибка API (' + response.status + '): ' + (data.error || 'неизвестно'));
                return;
            }

            displayResults(data);
            renderPlotComparison(data);
            loadHistory();
        } catch (error) {
            console.error('Ошибка при пересчёте:', error);
            alert('Ошибка: ' + error.message);
        }
    });

    function displayResults(data) {
        const base = data.base || {};
        const modified = data.modified || {};
        const deltas = data.deltas || {};

        document.getElementById('result').innerHTML = `
            <table>
                <thead><tr><th>Вариант</th><th>x1</th><th>x2</th><th>F</th></tr></thead>
                <tbody>
                    <tr><td>Базовый</td>
                        <td>${(base.x1 || 0).toFixed(2)}</td>
                        <td>${(base.x2 || 0).toFixed(2)}</td>
                        <td>${(base.F || 0).toFixed(2)}</td>
                    </tr>
                    <tr><td>Изменённый</td>
                        <td>${(modified.x1 || 0).toFixed(2)}</td>
                        <td>${(modified.x2 || 0).toFixed(2)}</td>
                        <td>${(modified.F || 0).toFixed(2)}</td>
                    </tr>
                    <tr><td>Отклонение</td>
                        <td>${(deltas.delta_x1 || 0).toFixed(2)}</td>
                        <td>${(deltas.delta_x2 || 0).toFixed(2)}</td>
                        <td>${(deltas.delta_F_abs || 0).toFixed(2)}</td>
                    </tr>
                </tbody>
            </table>
        `;

        const shadowPrice = data.shadow_price_capacity;
        const payback = data.payback_days;

        document.getElementById('sensitivity-info').innerHTML = `
            <p>Цена единицы первого ресурса:
                ${shadowPrice != null ? shadowPrice.toFixed(2) : '—'} ден.ед.</p>
            <p>Прирост прибыли: ${(data.additional_income_per_day || 0).toFixed(2)} ден.ед.</p>
            <p>Срок окупаемости:
                ${payback != null ? payback.toFixed(2) + ' дн.' : 'не рассчитан'}</p>
        `;
    }

    function renderPlotComparison(data) {
        const base = data.base || {};
        const modified = data.modified || {};
        const coeffs = base.coeffs || {};

        const plotData = addFeasibleArea([], coeffs);

        plotData.push({
            x: [base.x1],
            y: [base.x2],
            mode: 'markers',
            type: 'scatter',
            name: 'Базовое решение',
            marker: { symbol: 'star', size: 18, color: 'blue' }
        });

        plotData.push({
            x: [modified.x1],
            y: [modified.x2],
            mode: 'markers',
            type: 'scatter',
            name: 'После изменения',
            marker: { symbol: 'star', size: 18, color: 'red' }
        });

        Plotly.newPlot('plot-comparison', plotData, {
            title: 'Решение до и после изменения',
            xaxis: { title: 'x1' },
            yaxis: { title: 'x2' },
            showlegend: true
        }, { responsive: true });
    }

    async function loadHistory() {
        try {
            const response = await fetch('/api/sensitivity/history');
            const data = await response.json();
            const items = data.results || [];

            if (items.length === 0) {
                document.getElementById('history').innerHTML = '<h3>История</h3><p>Пусто</p>';
                return;
            }

            document.getElementById('history').innerHTML = '<h3>История</h3><ul>'
                + items.map(item => `<li>${new Date(item.created_at).toLocaleString('ru-RU')}: `
                    + `F = ${(item.new_result_F || 0).toFixed(2)}</li>`).join('')
                + '</ul>';
        } catch (error) {
            console.error('Ошибка истории:', error);
        }
    }

    loadHistory();
});
