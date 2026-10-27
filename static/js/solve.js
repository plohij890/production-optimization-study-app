function clearSimplexUi() {
    // Убираем таблицу симплекс-метода и её лог при переключении на другой метод.
    const table = document.getElementById('simplex-table');
    if (table) table.innerHTML = '';
    const log = document.getElementById('trace-log');
    if (log) log.innerText = '';
    const controls = document.getElementById('simplex-controls');
    if (controls) controls.style.display = 'none';
}

// Текущий метод решения (из скрытого поля, управляемого табами).
function getMethod() {
    const el = document.getElementById('method-current');
    return el ? el.value : 'simplex';
}

// Выбор метода: обновляет табы, скрытое поле и видимость параметров.
function selectMethod(method) {
    const el = document.getElementById('method-current');
    if (el) el.value = method;
    document.querySelectorAll('.tabs .tab').forEach(t => {
        t.classList.toggle('active', t.dataset.method === method);
    });
    updateMethodParams();
}

// Показывает параметры, соответствующие выбранному методу.
function updateMethodParams() {
    const method = getMethod();
    document.getElementById('grid-params').style.display = method === 'grid' ? 'block' : 'none';
    document.getElementById('hooke-params').style.display = method === 'hooke' ? 'block' : 'none';
    const simplexParams = document.getElementById('simplex-params');
    if (simplexParams) simplexParams.style.display = method === 'simplex' ? 'block' : 'none';
    if (method !== 'simplex') clearSimplexUi();
}

// Форматирует число без лишних нулей.
function fmtNumber(v) {
    if (v == null) return '';
    if (Math.abs(v - Math.round(v)) < 1e-9) return String(Math.round(v));
    return (Math.round(v * 10000) / 10000).toString();
}

// Показывает текущую задачу, построенную на вкладке «Задача».
function renderTaskSummary(coeffs) {
    const el = document.getElementById('task-summary');
    if (!el) return;

    if (!coeffs) {
        el.innerHTML = '<h3>Текущая задача</h3>' +
            '<p>Задача не задана. Перейдите на вкладку <a href="/task">Задача</a> ' +
            'и заполните исходные данные.</p>';
        return;
    }

    let cons;
    const list = coeffs.constraints || [];
    if (list.length) {
        cons = '<ul>' + list.map(c => {
            const label = c.name ? (c.name + (c.unit ? ', ' + c.unit : '')) : 'ресурс';
            return `<li>${label}: ${fmtNumber(c.a1)}·x1 + ${fmtNumber(c.a2)}·x2 ≤ ${fmtNumber(c.b)}</li>`;
        }).join('') + '</ul>';
    } else {
        cons = '<p class="text-muted">Используются ограничения по умолчанию: ' +
            '0.02·x1 + 0.04·x2 ≤ 24, 0.1·x1 + 0.4·x2 ≤ 160.</p>';
    }

    el.innerHTML = `<h3>Текущая задача</h3>
        <p>Целевая функция: F = ${fmtNumber(coeffs.c1)}·x1 + ${fmtNumber(coeffs.c2)}·x2 → max</p>
        <p>Ограничения:</p>${cons}
        <p class="mt-20"><a href="/task">Изменить задачу</a></p>`;
}

function drawGridFromRun(run) {
    const result = {
        best_point: [run.result_x1, run.result_x2],
        best_value: run.result_F,
        trace: run.trace
    };
    renderGridPlot(result, 'plot');
}

function drawHookeFromRun(run) {
    const result = {
        result_x1: run.result_x1,
        result_x2: run.result_x2,
        best_value: run.result_F,
        trace: run.trace
    };
    renderHookePlot(result, 'plot');
}

function drawSimplexFromRun(run) {
    const result = {
        best_point: [run.result_x1, run.result_x2],
        best_value: run.result_F,
        trace: run.trace,
        coeffs: run.coeffs || {}
    };
    renderSimplexPlot(result, 'plot');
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

        // Загружаем запись как текущую задачу.
        if (typeof saveTaskCoeffs === 'function') {
            saveTaskCoeffs(coeffs, { mode: 'expert' });
        }

        selectMethod(method);

        if (method === 'grid') {
            document.getElementById('h').value = params.h ?? 10;
        } else if (method === 'hooke') {
            const x0 = params.x0 || [0, 0];
            document.getElementById('x1_0').value = x0[0] ?? 0;
            document.getElementById('x2_0').value = x0[1] ?? 0;
            document.getElementById('h0').value = params.h0 ?? 100;
            document.getElementById('alpha').value = params.alpha ?? 0.5;
            document.getElementById('eps').value = params.eps ?? 0.001;
        }

        document.getElementById('res-x1').innerText = (run.result_x1 != null ? run.result_x1.toFixed(2) : '—');
        document.getElementById('res-x2').innerText = (run.result_x2 != null ? run.result_x2.toFixed(2) : '—');
        document.getElementById('res-f').innerText  = (run.result_F  != null ? run.result_F.toFixed(2)  : '—');
        document.getElementById('run-id').value = run.id;

        if (run.trace) {
            if (method === 'grid') drawGridFromRun(run);
            else if (method === 'hooke') drawHookeFromRun(run);
            else drawSimplexFromRun(run);
        }
        return true;
    } catch (e) {
        console.error('Не удалось восстановить сессию', e);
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
        // Симплекс-метод использует только коэффициенты и ограничения.
        data = { coeffs };
    }

    const response = await fetch(`/api/solve/${method}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });

    const resData = await response.json();
    if (resData.error) { alert('Ошибка: ' + resData.error); return; }

    const res = resData.result;
    document.getElementById('res-x1').innerText = res.best_point[0].toFixed(2);
    document.getElementById('res-x2').innerText = res.best_point[1].toFixed(2);
    document.getElementById('res-f').innerText = res.best_value.toFixed(2);
    document.getElementById('run-id').value = resData.run_id;

    const simplexControls = document.getElementById('simplex-controls');

    try {
        if (method === 'grid') {
            clearSimplexUi();
            renderGridPlot(res, 'plot');
        } else if (method === 'hooke') {
            clearSimplexUi();
            renderHookePlot({
                result_x1: res.best_point[0],
                result_x2: res.best_point[1],
                best_value: res.best_value,
                trace: res.trace
            }, 'plot');
        } else {
            res.coeffs = coeffs;
            renderSimplexPlot(res, 'plot');
            renderSimplexTable(res.trace, 'simplex-table');
            if (simplexControls) simplexControls.style.display = 'block';
        }
    } catch (e) {
        console.error('Plotly error:', e);
        alert('Ошибка отрисовки графика: ' + e.message);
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
    // Табы методов.
    document.querySelectorAll('.tabs .tab').forEach(tab => {
        tab.addEventListener('click', () => selectMethod(tab.dataset.method));
    });

    restoreFromSession();
    renderTaskSummary(loadTaskCoeffs());
    updateMethodParams();
});
