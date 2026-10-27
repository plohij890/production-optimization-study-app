document.addEventListener('DOMContentLoaded', () => {
    const deltaEquip = document.getElementById('delta-equip');
    const deltaIncome = document.getElementById('delta-income');
    const methodSelect = document.getElementById('method');
    const gridParams = document.getElementById('grid-params');
    const hookeParams = document.getElementById('hooke-params');
    const calcBtn = document.getElementById('calc-btn');

    deltaEquip.addEventListener('input', e => {
        document.getElementById('delta-equip-label').textContent = e.target.value + '%';
    });
    deltaIncome.addEventListener('input', e => {
        document.getElementById('delta-income-label').textContent = e.target.value + '%';
    });
    methodSelect.addEventListener('change', e => {
        const value = e.target.value;
        gridParams.style.display = value === 'grid' ? 'block' : 'none';
        hookeParams.style.display = value === 'hooke' ? 'block' : 'none';
    });

    calcBtn.addEventListener('click', async () => {
        try {
            const method = methodSelect.value;
            const payload = {
                method: method,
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
                // Симплекс-методу параметры не нужны; передаём для единообразия.
                simplex_params: {}
            };

            console.log('Отправка /api/sensitivity:', payload);

            const res = await fetch('/api/sensitivity', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await res.json();
            console.log('Ответ API:', data);

            if (!res.ok) {
                alert('Ошибка API (' + res.status + '): ' + (data.error || 'неизвестно'));
                return;
            }

            displayResults(data);
            renderPlotComparison(data);
            loadHistory();
        } catch (e) {
            console.error('Ошибка при пересчёте:', e);
            alert('Ошибка: ' + e.message);
        }
    });

    function displayResults(data) {
        const base = data.base || {};
        const modified = data.modified || {};
        const deltas = data.deltas || {};

        document.getElementById('result').innerHTML = `
            <table border="1">
                <tr><th></th><th>x1</th><th>x2</th><th>F</th></tr>
                <tr><td>Base</td>
                    <td>${(base.x1 ?? 0).toFixed(2)}</td>
                    <td>${(base.x2 ?? 0).toFixed(2)}</td>
                    <td>${(base.F ?? 0).toFixed(2)}</td>
                </tr>
                <tr><td>Modified</td>
                    <td>${(modified.x1 ?? 0).toFixed(2)}</td>
                    <td>${(modified.x2 ?? 0).toFixed(2)}</td>
                    <td>${(modified.F ?? 0).toFixed(2)}</td>
                </tr>
                <tr><td>Δ</td>
                    <td>${(deltas.delta_x1 ?? 0).toFixed(2)}</td>
                    <td>${(deltas.delta_x2 ?? 0).toFixed(2)}</td>
                    <td>${(deltas.delta_F_abs ?? 0).toFixed(2)}</td>
                </tr>
            </table>
        `;

        document.getElementById('sensitivity-info').innerHTML = `
            <p>Теневая цена часа: ${(data.shadow_price_equipment ?? 0).toFixed(2)} ден.ед./ч</p>
            <p>Прирост в день: ${(data.additional_income_per_day ?? 0).toFixed(2)} ден.ед.</p>
            <p>Окупаемость за 100 дней: ${
                data.payback_days_100 != null 
                    ? data.payback_days_100.toFixed(2) + ' ден.ед.' 
                    : 'N/A'
            }</p>
        `;
    }

    function renderPlotComparison(data) {
        const base = data.base || {};
        const modified = data.modified || {};
        const plotData = [
            {
                x: [base.x1], y: [base.x2],
                mode: 'markers', type: 'scatter', name: 'Base',
                marker: { symbol: 'star', size: 18, color: 'blue' }
            },
            {
                x: [modified.x1], y: [modified.x2],
                mode: 'markers', type: 'scatter', name: 'Modified',
                marker: { symbol: 'star', size: 18, color: 'red' }
            },
            {
                x: [800], y: [200],
                mode: 'markers', type: 'scatter', name: 'Эталон (800, 200)',
                marker: { symbol: 'diamond', size: 15, color: 'green' }
            },
            { x: [0, 1200], y: [600, 0], mode: 'lines', name: 'x1+2x2=1200',
              line: { dash: 'dash', color: 'gray' } },
            { x: [0, 1600], y: [400, 0], mode: 'lines', name: 'x1+4x2=1600',
              line: { dash: 'dash', color: 'gray' } }
        ];

        Plotly.newPlot('plot-comparison', plotData, {
            title: 'До и после изменения',
            xaxis: { title: 'x1' },
            yaxis: { title: 'x2' }
        }, { responsive: true });
    }

    async function loadHistory() {
        try {
            const res = await fetch('/api/sensitivity/history');
            const data = await res.json();
            const items = data.results || [];
            if (items.length === 0) {
                document.getElementById('history').innerHTML = '<h3>История</h3><p>Пусто</p>';
                return;
            }
            document.getElementById('history').innerHTML = '<h3>История</h3><ul>' + 
                items.map(r => 
                    `<li>${r.created_at || ''}: F = ${(r.new_result_F ?? 0).toFixed(2)}</li>`
                ).join('') + '</ul>';
        } catch (e) {
            console.error('Ошибка истории:', e);
        }
    }

    loadHistory();
});
