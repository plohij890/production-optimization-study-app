function clearSimplexUi() {
    const table = document.getElementById('simplex-table');
    if (table) table.innerHTML = '';
    const log = document.getElementById('trace-log');
    if (log) log.innerText = '';
    const controls = document.getElementById('simplex-controls');
    if (controls) controls.style.display = 'none';
}

function clearHookeUi() {
    const steps = document.getElementById('hooke-steps');
    if (steps) steps.innerHTML = '';
    const controls = document.getElementById('hooke-controls');
    if (controls) controls.style.display = 'none';
}

function selectMethod(method) {
    setMethod(method);
    if (method !== 'simplex') clearSimplexUi();
    if (method !== 'hooke') clearHookeUi();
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
    renderHookeSteps(run.trace, 'hooke-steps');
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

function rememberRun(run) {
    try {
        sessionStorage.setItem('lastSolveRun', JSON.stringify(run));
    } catch (error) {
        console.error('Не удалось сохранить последний расчёт', error);
    }
}

function applyRun(run) {
    const coeffs = run.coeffs || {};
    const params = run.method_params || {};
    const method = run.method || 'simplex';

    if (typeof saveTaskCoeffs === 'function') {
        saveTaskCoeffs(coeffs);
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
}

function restoreFromSession() {
    const raw = sessionStorage.getItem('loadedRun');
    if (raw) {
        try {
            const run = JSON.parse(raw);
            sessionStorage.removeItem('loadedRun');
            rememberRun(run);
            return applyRun(run);
        } catch (error) {
            console.error('Не удалось восстановить сессию', error);
            return false;
        }
    }

    const last = sessionStorage.getItem('lastSolveRun');
    if (!last) return false;

    try {
        const run = JSON.parse(last);
        const current = typeof loadTaskCoeffs === 'function' ? loadTaskCoeffs() : null;
        if (current && JSON.stringify(current) !== JSON.stringify(run.coeffs)) {
            return false;
        }
        return applyRun(run);
    } catch (error) {
        console.error('Не удалось восстановить последний расчёт', error);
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

    const data = { coeffs, ...collectMethodParams(method) };

    const response = await fetch(`/api/solve/${method}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });

    let responseData;
    try {
        responseData = await response.json();
    } catch (error) {
        alert(`Ошибка сервера (код ${response.status}). Попробуйте ещё раз.`);
        return;
    }

    if (!response.ok || responseData.error) {
        alert('Ошибка: ' + (responseData.error || `код ${response.status}`));
        return;
    }

    const result = responseData.result;
    document.getElementById('res-x1').innerText = result.best_point[0].toFixed(2);
    document.getElementById('res-x2').innerText = result.best_point[1].toFixed(2);
    document.getElementById('res-f').innerText = result.best_value.toFixed(2);
    document.getElementById('run-id').value = responseData.run_id;

    rememberRun({
        id: responseData.run_id,
        method,
        method_params: collectMethodParams(method),
        coeffs,
        result_x1: result.best_point[0],
        result_x2: result.best_point[1],
        result_F: result.best_value,
        trace: result.trace
    });

    const simplexControls = document.getElementById('simplex-controls');

    try {
        if (method === 'grid') {
            clearSimplexUi();
            clearHookeUi();
            renderGridPlot(result, 'plot', coeffs);
        } else if (method === 'hooke') {
            clearSimplexUi();
            renderHookePlot({
                result_x1: result.best_point[0],
                result_x2: result.best_point[1],
                best_value: result.best_value,
                trace: result.trace
            }, 'plot', coeffs);
            renderHookeSteps(result.trace, 'hooke-steps');
        } else {
            clearHookeUi();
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
    if (!runId) {
        alert('Сначала выполните расчёт.');
        return;
    }

    if (format === 'png') {
        exportPlotAsPng('plot', `run_${runId}.png`);
        return;
    }
    window.location.href = `/api/export/${runId}.${format}`;
}

document.addEventListener('DOMContentLoaded', () => {
    document.addEventListener('methodchange', () => {
        if (getMethod() !== 'simplex') clearSimplexUi();
    });

    initMethodTabs();
    restoreFromSession();
    renderTaskSummary(loadTaskCoeffs());
});
