function clearSimplexUi() {
    const table = document.getElementById('simplex-table');
    if (table) table.innerHTML = '';
    const log = document.getElementById('trace-log');
    if (log) log.innerText = '';
    const controls = document.getElementById('simplex-controls');
    if (controls) controls.style.display = 'none';
}

function getMethod() {
    const element = document.getElementById('method-current');
    return element ? element.value : 'simplex';
}

function selectMethod(method) {
    const element = document.getElementById('method-current');
    if (element) element.value = method;
    document.querySelectorAll('.tabs .tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.method === method);
    });
    updateMethodParams();
}

function updateMethodParams() {
    const method = getMethod();
    document.getElementById('grid-params').style.display = method === 'grid' ? 'block' : 'none';
    document.getElementById('hooke-params').style.display = method === 'hooke' ? 'block' : 'none';
    const simplexParams = document.getElementById('simplex-params');
    if (simplexParams) simplexParams.style.display = method === 'simplex' ? 'block' : 'none';
    if (method !== 'simplex') clearSimplexUi();
}

function fmtNumber(value) {
    if (value == null) return '';
    if (Math.abs(value - Math.round(value)) < 1e-9) return String(Math.round(value));
    return (Math.round(value * 10000) / 10000).toString();
}

function renderTaskSummary(coeffs) {
    const element = document.getElementById('task-summary');
    if (!element) return;

    if (!coeffs) {
        element.innerHTML = '<h3>Текущая задача</h3>'
            + '<p>Задача не задана. Перейдите на вкладку <a href="/task">Задача</a> '
            + 'и заполните исходные данные.</p>';
        return;
    }

    let constraints;
    const list = coeffs.constraints || [];
    if (list.length) {
        constraints = '<ul>' + list.map(item => {
            const label = item.name ? (item.name + (item.unit ? ', ' + item.unit : '')) : 'ресурс';
            return `<li>${label}: ${fmtNumber(item.a1)}·x1 + ${fmtNumber(item.a2)}·x2 `
                + `≤ ${fmtNumber(item.b)}</li>`;
        }).join('') + '</ul>';
    } else {
        constraints = '<p class="text-muted">Используются ограничения по умолчанию: '
            + '0.02·x1 + 0.04·x2 ≤ 24, 0.1·x1 + 0.4·x2 ≤ 160.</p>';
    }

    element.innerHTML = `<h3>Текущая задача</h3>
        <p>Целевая функция: F = ${fmtNumber(coeffs.c1)}·x1 + ${fmtNumber(coeffs.c2)}·x2 → max</p>
        <p>Ограничения:</p>${constraints}
        <p class="mt-20"><a href="/task">Изменить задачу</a></p>`;
}

function drawGridFromRun(run) {
    renderGridPlot({
        best_point: [run.result_x1, run.result_x2],
        best_value: run.result_F,
        trace: run.trace
    }, 'plot', run.coeffs);
}

function drawHookeFromRun(run) {
    renderHookePlot({
        result_x1: run.result_x1,
        result_x2: run.result_x2,
        best_value: run.result_F,
        trace: run.trace
    }, 'plot', run.coeffs);
}

function drawSimplexFromRun(run) {
    renderSimplexPlot({
        best_point: [run.result_x1, run.result_x2],
        best_value: run.result_F,
        trace: run.trace,
        coeffs: run.coeffs || {}
    }, 'plot');
    renderSimplexTable(run.trace, 'simplex-table');
    const controls = document.getElementById('simplex-controls');
    if (controls) controls.style.display = 'block';
}

function restoreFromSession() {
    const raw = sessionStorage.getItem('loadedRun');
    if (!raw) return false;

    try {
        const run = JSON.parse(raw);
        sessionStorage.removeItem('loadedRun');

        const coeffs = run.coeffs || {};
        const params = run.method_params || {};
        const method = run.method || 'simplex';

        if (typeof saveTaskCoeffs === 'function') {
            saveTaskCoeffs(coeffs, { mode: 'expert' });
        }

        selectMethod(method);

        if (method === 'grid') {
            document.getElementById('h').value = params.h != null ? params.h : 10;
        } else if (method === 'hooke') {
            const x0 = params.x0 || [0, 0];
            document.getElementById('x1_0').value = x0[0] != null ? x0[0] : 0;
            document.getElementById('x2_0').value = x0[1] != null ? x0[1] : 0;
            document.getElementById('h0').value = params.h0 != null ? params.h0 : 100;
            document.getElementById('alpha').value = params.alpha != null ? params.alpha : 0.5;
            document.getElementById('eps').value = params.eps != null ? params.eps : 0.001;
        }

        document.getElementById('res-x1').innerText = run.result_x1 != null ? run.result_x1.toFixed(2) : '—';
        document.getElementById('res-x2').innerText = run.result_x2 != null ? run.result_x2.toFixed(2) : '—';
        document.getElementById('res-f').innerText = run.result_F != null ? run.result_F.toFixed(2) : '—';
        document.getElementById('run-id').value = run.id;

        if (run.trace) {
            if (method === 'grid') drawGridFromRun(run);
            else if (method === 'hooke') drawHookeFromRun(run);
            else drawSimplexFromRun(run);
        }
        return true;
    } catch (error) {
        console.error('Не удалось восстановить сессию', error);
        return false;
    }
}

async function solve() {
    const method = getMethod();
    const coeffs = loadTaskCoeffs();

    if (!coeffs) {
        alert('Сначала задайте задачу на вкладке «Задача».');
        window.location.href = '/task';
        return;
    }

    let data;
    if (method === 'grid') {
        data = { coeffs, h: parseFloat(document.getElementById('h').value) };
    } else if (method === 'hooke') {
        data = {
            coeffs,
            x0: [
                parseFloat(document.getElementById('x1_0').value),
                parseFloat(document.getElementById('x2_0').value)
            ],
            h0: parseFloat(document.getElementById('h0').value),
            alpha: parseFloat(document.getElementById('alpha').value),
            eps: parseFloat(document.getElementById('eps').value)
        };
    } else {
        data = { coeffs };
    }

    const response = await fetch(`/api/solve/${method}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });

    const responseData = await response.json();
    if (responseData.error) {
        alert('Ошибка: ' + responseData.error);
        return;
    }

    const result = responseData.result;
    document.getElementById('res-x1').innerText = result.best_point[0].toFixed(2);
    document.getElementById('res-x2').innerText = result.best_point[1].toFixed(2);
    document.getElementById('res-f').innerText = result.best_value.toFixed(2);
    document.getElementById('run-id').value = responseData.run_id;

    const simplexControls = document.getElementById('simplex-controls');

    try {
        if (method === 'grid') {
            clearSimplexUi();
            renderGridPlot(result, 'plot', coeffs);
        } else if (method === 'hooke') {
            clearSimplexUi();
            renderHookePlot({
                result_x1: result.best_point[0],
                result_x2: result.best_point[1],
                best_value: result.best_value,
                trace: result.trace
            }, 'plot', coeffs);
        } else {
            result.coeffs = coeffs;
            renderSimplexPlot(result, 'plot');
            renderSimplexTable(result.trace, 'simplex-table');
            if (simplexControls) simplexControls.style.display = 'block';
        }
    } catch (error) {
        console.error('Plotly error:', error);
        alert('Ошибка отрисовки графика: ' + error.message);
    }
}

async function exportRun(format) {
    const runId = document.getElementById('run-id').value;
    if (!runId) return;

    if (format === 'png') {
        exportPlotAsPng('plot', `run_${runId}.png`);
        return;
    }
    window.location.href = `/api/export/${runId}.${format}`;
}

document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.tabs .tab').forEach(tab => {
        tab.addEventListener('click', () => selectMethod(tab.dataset.method));
    });

    restoreFromSession();
    renderTaskSummary(loadTaskCoeffs());
    updateMethodParams();
});
