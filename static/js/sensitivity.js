let analysisRunId = null;
let analysisRunCoeffs = null;

function bindRange(inputId, labelId) {
    const input = document.getElementById(inputId);
    const label = document.getElementById(labelId);
    if (!input || !label) return;
    input.addEventListener('input', event => {
        label.textContent = event.target.value + '%';
    });
}

function setBusy(busy) {
    const button = document.getElementById('calc-btn');
    if (!button) return;
    button.disabled = busy;
    button.textContent = busy ? 'Считаю…' : 'Пересчитать';
}

function methodCaption(method) {
    const label = METHOD_LABELS[method] || method;
    if (method === 'grid') {
        const h = readNumber('h');
        return Number.isFinite(h) ? `${label} (h = ${h})` : label;
    }
    return label;
}

function applyMethodParams(method, params) {
    if (!params) return;
    if (method === 'grid') {
        if (params.h != null) document.getElementById('h').value = params.h;
        return;
    }
    if (method === 'hooke') {
        const x0 = params.x0 || [0, 0];
        document.getElementById('x1_0').value = x0[0] != null ? x0[0] : 0;
        document.getElementById('x2_0').value = x0[1] != null ? x0[1] : 0;
        if (params.h0 != null) document.getElementById('h0').value = params.h0;
        if (params.alpha != null) document.getElementById('alpha').value = params.alpha;
        if (params.eps != null) document.getElementById('eps').value = params.eps;
    }
}

function restoreAnalysisRun() {
    const raw = sessionStorage.getItem('loadedAnalysisRun');
    if (!raw) return false;

    try {
        const run = JSON.parse(raw);
        sessionStorage.removeItem('loadedAnalysisRun');

        if (run.coeffs && typeof saveTaskCoeffs === 'function') {
            saveTaskCoeffs(run.coeffs);
        }
        analysisRunId = run.id || null;
        analysisRunCoeffs = run.coeffs ? JSON.stringify(run.coeffs) : null;

        setMethod(run.method || 'simplex');
        applyMethodParams(run.method, run.method_params || {});

        const hidden = document.getElementById('analysis-run-id');
        if (hidden) hidden.value = analysisRunId || '';
        return true;
    } catch (error) {
        console.error('Не удалось восстановить сессию анализа', error);
        return false;
    }
}

function currentAnalysisRunId() {
    const hidden = document.getElementById('analysis-run-id');
    if (analysisRunId) return analysisRunId;
    return hidden && hidden.value ? Number(hidden.value) : null;
}

async function recalculate() {
    const coeffs = typeof loadTaskCoeffs === 'function' ? loadTaskCoeffs() : null;
    if (!coeffs) {
        alert('Сначала задайте задачу на вкладке «Задача».');
        window.location.href = '/task';
        return;
    }

    const method = getMethod();
    const cost = parseFloat(document.getElementById('modernization-cost').value);
    const payload = {
        method,
        coeffs,
        ...collectMethodParams(method),
        delta_equip: parseFloat(document.getElementById('delta-equip').value),
        delta_income: parseFloat(document.getElementById('delta-income').value),
        modernization_cost: Number.isFinite(cost) && cost > 0 ? cost : null
    };

    const coeffsKey = JSON.stringify(coeffs);
    if (analysisRunId && analysisRunCoeffs === coeffsKey) {
        payload.base_run_id = analysisRunId;
    }

    setBusy(true);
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

        if (data.base_run_id) {
            analysisRunId = data.base_run_id;
            analysisRunCoeffs = coeffsKey;
            const hidden = document.getElementById('analysis-run-id');
            if (hidden) hidden.value = analysisRunId;
        }

        document.getElementById('results').hidden = false;
        displayResults(data, method);
        renderPlotComparison(data);
        loadHistory();
    } catch (error) {
        console.error('Ошибка при пересчёте:', error);
        alert('Ошибка: ' + error.message);
    } finally {
        setBusy(false);
    }
}

function displayResults(data, method) {
    const base = data.base || {};
    const modified = data.modified || {};
    const deltas = data.deltas || {};

    const shadowPrice = data.shadow_price_capacity;
    const payback = data.payback_days;
    const isMin = base.coeffs && base.coeffs.objective === 'min';
    const benefitLabel = isMin ? 'Улучшение целевой функции' : 'Прирост прибыли';

    document.getElementById('sensitivity-info').innerHTML = `
        <p>Метод пересчёта: <strong>${methodCaption(method)}</strong></p>
        <p>Цена единицы первого ресурса:
            ${shadowPrice != null ? shadowPrice.toFixed(2) : '—'} ден.ед.</p>
        <p>${benefitLabel}: ${(data.additional_income_per_day || 0).toFixed(2)} ден.ед.</p>
        <p>Срок окупаемости:
            ${payback != null ? payback.toFixed(2) + ' дн.' : 'не рассчитан'}</p>
    `;

    const summaryBox = document.getElementById('sensitivity-summary');
    if (summaryBox) {
        if (data.summary) {
            summaryBox.hidden = false;
            summaryBox.innerHTML = `<h4>Вывод словами</h4><p>${data.summary}</p>`;
        } else {
            summaryBox.hidden = true;
            summaryBox.innerHTML = '';
        }
    }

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
        marker: { symbol: 'star', size: 18, color: PLOT_PALETTE.grid }
    });

    plotData.push({
        x: [modified.x1],
        y: [modified.x2],
        mode: 'markers',
        type: 'scatter',
        name: 'После изменения',
        marker: { symbol: 'star', size: 18, color: PLOT_PALETTE.optimum }
    });

    Plotly.newPlot(
        'plot-comparison',
        plotData,
        plotLayout('Решение до и после изменения'),
        plotConfig()
    );
}

function exportAnalysis(format) {
    const runId = currentAnalysisRunId();
    if (!runId) {
        alert('Сначала загрузите решение или выполните пересчёт.');
        return;
    }

    if (format === 'png') {
        exportPlotAsPng('plot-comparison', `analysis_${runId}.png`);
        return;
    }
    window.location.href = `/api/export/${runId}.${format}`;
}

function exportAnalysisPdf() {
    const runId = currentAnalysisRunId();
    if (!runId) {
        alert('Сначала загрузите решение или выполните пересчёт.');
        return;
    }

    const cost = parseFloat(document.getElementById('modernization-cost').value);
    exportRunPdf(runId, {
        containerId: 'plot-comparison',
        includeSensitivity: true,
        deltaEquip: parseFloat(document.getElementById('delta-equip').value),
        deltaIncome: parseFloat(document.getElementById('delta-income').value),
        modernizationCost: Number.isFinite(cost) && cost > 0 ? cost : null
    });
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
                + `${METHOD_LABELS[item.new_method] || item.new_method}, `
                + `Δ времени ${item.delta_equip}%, Δ коэффициентов ${item.delta_income}%, `
                + `F = ${(item.new_result_F || 0).toFixed(2)}</li>`).join('')
            + '</ul>';
    } catch (error) {
        console.error('Ошибка истории:', error);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    initMethodTabs();
    bindRange('delta-equip', 'delta-equip-label');
    bindRange('delta-income', 'delta-income-label');

    const calcButton = document.getElementById('calc-btn');
    if (calcButton) calcButton.addEventListener('click', recalculate);

    const form = document.getElementById('sensitivity-form');
    if (form) {
        form.addEventListener('submit', event => {
            event.preventDefault();
            recalculate();
        });
    }

    const restored = restoreAnalysisRun();
    renderTaskSummary(loadTaskCoeffs());
    loadHistory();

    if (restored) {
        recalculate();
    }
});
