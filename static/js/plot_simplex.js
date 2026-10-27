// Визуализация и пошаговые таблицы для симплекс-метода.

// --- Вспомогательные функции ---

// Точка базисного решения по таблице и списку базисных переменных.
function _simplexPoint(tableau, basis) {
    let x1 = 0.0, x2 = 0.0;
    for (let i = 0; i < basis.length; i++) {
        const row = tableau[i];
        if (!row) continue;
        const val = row[row.length - 1];
        if (basis[i] === 'x1') x1 = val;
        else if (basis[i] === 'x2') x2 = val;
    }
    return [x1, x2];
}

// Точка пересечения двух прямых a1*x1 + a2*x2 = b.
function _simplexIntersect(l1, l2) {
    const det = l1.a1 * l2.a2 - l2.a1 * l1.a2;
    if (Math.abs(det) < 1e-12) return null;
    const x1 = (l1.b * l2.a2 - l2.b * l1.a2) / det;
    const x2 = (l1.a1 * l2.b - l2.a1 * l1.b) / det;
    if (!isFinite(x1) || !isFinite(x2)) return null;
    return [x1, x2];
}

// Многоугольник допустимой области по ограничениям.
function _simplexFeasibleRegion(constraints) {
    if (!constraints || !constraints.length) return null;
    const lines = constraints.map(c => ({ a1: +c.a1, a2: +c.a2, b: +c.b }));
    // Оси координат x1 = 0 и x2 = 0.
    lines.push({ a1: 1, a2: 0, b: 0 });
    lines.push({ a1: 0, a2: 1, b: 0 });

    const pts = [];
    for (let i = 0; i < lines.length; i++) {
        for (let j = i + 1; j < lines.length; j++) {
            const p = _simplexIntersect(lines[i], lines[j]);
            if (p) pts.push(p);
        }
    }

    const eps = 1e-6;
    const feas = pts.filter(([x1, x2]) => {
        if (x1 < -eps || x2 < -eps) return false;
        return constraints.every(c => (+c.a1) * x1 + (+c.a2) * x2 <= (+c.b) + eps);
    });
    if (feas.length < 3) return null;

    // Упорядочиваем вершины по углу вокруг центроида.
    const cx = feas.reduce((s, p) => s + p[0], 0) / feas.length;
    const cy = feas.reduce((s, p) => s + p[1], 0) / feas.length;
    feas.sort((a, b) => Math.atan2(a[1] - cy, a[0] - cx) - Math.atan2(b[1] - cy, b[0] - cx));

    const x = feas.map(p => p[0]);
    const y = feas.map(p => p[1]);
    x.push(x[0]); y.push(y[0]); // замыкаем контур
    return { x, y };
}

// --- График ---

function renderSimplexPlot(result, containerId) {
    const trace = result.trace || {};
    const iterations = trace.iterations || [];
    const finalTab = trace.final_tableau || [];
    const finalBasis = trace.final_basis || [];

    // Траектория: базисные решения по итерациям + финальная точка.
    const path = iterations.map(it => _simplexPoint(it.tableau, it.basis));
    if (finalTab.length) path.push(_simplexPoint(finalTab, finalBasis));

    const pathX = path.map(p => p[0]);
    const pathY = path.map(p => p[1]);

    // Все посещённые вершины (уникальные).
    const vX = [], vY = [];
    const seen = new Set();
    path.forEach(p => {
        const key = `${Math.round(p[0] * 1e6)}_${Math.round(p[1] * 1e6)}`;
        if (!seen.has(key)) { seen.add(key); vX.push(p[0]); vY.push(p[1]); }
    });

    const best = result.best_point || (path.length ? path[path.length - 1] : [0, 0]);

    const data = [];

    // Область допустимых решений и линии ограничений.
    const coeffs = result.coeffs || {};
    const constraints = coeffs.constraints || [];
    if (constraints.length) {
        const region = _simplexFeasibleRegion(constraints);
        if (region) {
            data.push({
                x: region.x, y: region.y, mode: 'lines', type: 'scatter',
                name: 'Допустимая область', fill: 'toself',
                fillcolor: 'rgba(0,123,255,0.12)',
                line: { color: 'rgba(0,123,255,0.6)', width: 1 }
            });
        }
    }

    data.push({
        x: pathX, y: pathY, mode: 'lines+markers', type: 'scatter',
        name: 'Траектория', line: { color: 'orange', width: 2 },
        marker: { color: 'orange', size: 8 }
    });

    data.push({
        x: vX, y: vY, mode: 'markers', type: 'scatter',
        name: 'Вершины', marker: { color: 'royalblue', size: 10, symbol: 'circle-open' }
    });

    data.push({
        x: [800], y: [200], mode: 'markers', type: 'scatter',
        name: 'Эталон (800, 200)', marker: { size: 15, color: 'green', symbol: 'diamond' }
    });

    data.push({
        x: [best[0]], y: [best[1]], mode: 'markers', type: 'scatter',
        name: 'Оптимум', marker: { size: 18, color: 'red', symbol: 'star' }
    });

    const layout = {
        title: 'Симплекс-метод',
        xaxis: { title: 'x1 (усилители)' },
        yaxis: { title: 'x2 (приёмники)' },
        showlegend: true
    };
    Plotly.newPlot(containerId, data, layout, { responsive: true });
}

// --- Пошаговые таблицы ---

const _simplexState = { trace: null, step: 0, containerId: null };

function _simplexFormat(v) {
    if (v == null) return '';
    if (Math.abs(v - Math.round(v)) < 1e-9) return String(Math.round(v));
    return (Math.round(v * 10000) / 10000).toString();
}

function _simplexSteps() {
    const t = _simplexState.trace || {};
    return (t.iterations || []).length + 1; // + финальный шаг
}

function renderSimplexTable(trace, containerId) {
    _simplexState.trace = trace || {};
    _simplexState.step = 0;
    _simplexState.containerId = containerId;
    _wireSimplexControls();
    _renderSimplexStep();
}

function _wireSimplexControls() {
    const prev = document.getElementById('simplex-prev');
    const next = document.getElementById('simplex-next');
    const slider = document.getElementById('simplex-slider');
    if (prev) prev.onclick = () => { if (_simplexState.step > 0) { _simplexState.step--; _renderSimplexStep(); } };
    if (next) next.onclick = () => { if (_simplexState.step < _simplexSteps() - 1) { _simplexState.step++; _renderSimplexStep(); } };
    if (slider) {
        slider.max = String(_simplexSteps() - 1);
        slider.value = String(_simplexState.step);
        slider.oninput = () => { _simplexState.step = parseInt(slider.value, 10); _renderSimplexStep(); };
    }
}

function _renderSimplexStep() {
    const container = document.getElementById(_simplexState.containerId);
    if (!container) return;
    const trace = _simplexState.trace || {};
    const iterations = trace.iterations || [];
    const total = _simplexSteps();
    const step = _simplexState.step;

    let tableau, basis, variables, entering = null, leaving = null, pivotRow = -1, pivotCol = -1;
    if (step < iterations.length) {
        const it = iterations[step];
        tableau = it.tableau;
        basis = it.basis;
        variables = it.variables;
        entering = it.entering;
        leaving = it.leaving;
        pivotRow = it.pivot_row;
        pivotCol = it.pivot_col;
    } else {
        tableau = trace.final_tableau || [];
        basis = trace.final_basis || [];
        variables = iterations.length ? iterations[0].variables : ['x1', 'x2', 's1', 's2'];
    }
    if (!variables) variables = ['x1', 'x2', 's1', 's2'];

    const objective = tableau.length ? tableau[tableau.length - 1][tableau[tableau.length - 1].length - 1] : 0;

    let html = '<h4>Симплекс-таблица</h4>';
    html += `<input type="range" id="simplex-slider" min="0" max="${total - 1}" value="${step}" style="width:100%">`;
    html += '<table border="1" cellpadding="4" style="border-collapse:collapse">';
    html += '<thead><tr><th>Базис</th>';
    variables.forEach(v => { html += `<th>${v}</th>`; });
    html += '<th>RHS</th></tr></thead><tbody>';
    tableau.forEach((row, i) => {
        const label = i < basis.length ? basis[i] : 'Z';
        html += `<tr><td><b>${label}</b></td>`;
        row.forEach((cell, j) => {
            let style = '';
            if (i === pivotRow && j === pivotCol) style = ' style="background:#ffd54f;font-weight:bold"';
            else if (i === tableau.length - 1) style = ' style="background:#f0f0f0"';
            html += `<td${style}>${_simplexFormat(cell)}</td>`;
        });
        html += '</tr>';
    });
    html += '</tbody></table>';

    html += `<p><b>Z = ${_simplexFormat(objective)}</b>`;
    if (entering) html += ` | входящая: <b>${entering}</b>`;
    if (leaving) html += ` | выходящая: <b>${leaving}</b>`;
    if (!entering && step >= iterations.length) html += ' | оптимум достигнут';
    html += `</p>`;
    html += `<p>Базис: [${basis.join(', ')}]</p>`;

    container.innerHTML = html;

    const label = document.getElementById('simplex-step-label');
    if (label) label.innerText = step < iterations.length ? `Шаг ${step + 1} / ${total - 1}` : 'Финал';

    const log = document.getElementById('trace-log');
    if (log) {
        log.innerText = `Итерация ${step < iterations.length ? step : 'финал'}. `
            + `Базис: ${basis.join(', ')}. Z = ${_simplexFormat(objective)}.`
            + (entering ? ` Входящая: ${entering}, выходящая: ${leaving}.` : '');
    }

    // Синхронизируем слайдер, если он был перерисован.
    const slider = document.getElementById('simplex-slider');
    if (slider) { slider.value = String(step); slider.oninput = () => { _simplexState.step = parseInt(slider.value, 10); _renderSimplexStep(); }; }
}

// Полный вывод всех итераций (для страницы истории).
function renderSimplexTrace(trace, containerId) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const iterations = (trace && trace.iterations) || [];
    let text = '';
    iterations.forEach(it => {
        text += `--- Итерация ${it.iteration}: базис [${it.basis.join(', ')}], `;
        text += `входящая ${it.entering}, выходящая ${it.leaving}, Z = ${_simplexFormat(it.objective)} ---\n`;
        it.tableau.forEach(row => { text += row.map(_simplexFormat).join('\t') + '\n'; });
        text += '\n';
    });
    if (trace && trace.final_tableau) {
        text += `--- Финал: базис [${(trace.final_basis || []).join(', ')}] ---\n`;
        trace.final_tableau.forEach(row => { text += row.map(_simplexFormat).join('\t') + '\n'; });
    }
    el.innerText = text;
}
