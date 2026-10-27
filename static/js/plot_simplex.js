function simplexPoint(tableau, basis) {
    let x1 = 0.0;
    let x2 = 0.0;
    for (let i = 0; i < basis.length; i += 1) {
        const row = tableau[i];
        if (!row) continue;
        const value = row[row.length - 1];
        if (basis[i] === 'x1') x1 = value;
        else if (basis[i] === 'x2') x2 = value;
    }
    return [x1, x2];
}

function renderSimplexPlot(result, containerId) {
    const trace = result.trace || {};
    const iterations = trace.iterations || [];
    const finalTableau = trace.final_tableau || [];
    const finalBasis = trace.final_basis || [];

    const path = iterations.map(item => simplexPoint(item.tableau, item.basis));
    if (finalTableau.length) path.push(simplexPoint(finalTableau, finalBasis));

    const verticesX = [];
    const verticesY = [];
    const seen = new Set();
    path.forEach(point => {
        const key = `${Math.round(point[0] * 1e6)}_${Math.round(point[1] * 1e6)}`;
        if (!seen.has(key)) {
            seen.add(key);
            verticesX.push(point[0]);
            verticesY.push(point[1]);
        }
    });

    const best = result.best_point || (path.length ? path[path.length - 1] : [0, 0]);
    const data = addFeasibleArea([], result.coeffs || {});

    data.push({
        x: path.map(point => point[0]),
        y: path.map(point => point[1]),
        mode: 'lines+markers',
        type: 'scatter',
        name: 'Траектория',
        line: { color: 'orange', width: 2 },
        marker: { color: 'orange', size: 8 }
    });

    data.push({
        x: verticesX,
        y: verticesY,
        mode: 'markers',
        type: 'scatter',
        name: 'Вершины',
        marker: { color: 'royalblue', size: 10, symbol: 'circle-open' }
    });

    data.push({
        x: [best[0]],
        y: [best[1]],
        mode: 'markers',
        type: 'scatter',
        name: 'Оптимум',
        marker: { size: 18, color: 'red', symbol: 'star' }
    });

    Plotly.newPlot(containerId, data, {
        title: 'Симплекс-метод',
        xaxis: { title: 'x1' },
        yaxis: { title: 'x2' },
        showlegend: true
    }, { responsive: true });
}

const simplexState = { trace: null, step: 0, containerId: null };

function simplexFormat(value) {
    if (value == null) return '';
    if (Math.abs(value - Math.round(value)) < 1e-9) return String(Math.round(value));
    return (Math.round(value * 10000) / 10000).toString();
}

function simplexSteps() {
    const trace = simplexState.trace || {};
    return (trace.iterations || []).length + 1;
}

function renderSimplexTable(trace, containerId) {
    simplexState.trace = trace || {};
    simplexState.step = 0;
    simplexState.containerId = containerId;
    wireSimplexControls();
    renderSimplexStep();
}

function wireSimplexControls() {
    const prev = document.getElementById('simplex-prev');
    const next = document.getElementById('simplex-next');
    const slider = document.getElementById('simplex-slider');

    if (prev) {
        prev.onclick = () => {
            if (simplexState.step > 0) {
                simplexState.step -= 1;
                renderSimplexStep();
            }
        };
    }
    if (next) {
        next.onclick = () => {
            if (simplexState.step < simplexSteps() - 1) {
                simplexState.step += 1;
                renderSimplexStep();
            }
        };
    }
    if (slider) {
        slider.max = String(simplexSteps() - 1);
        slider.value = String(simplexState.step);
        slider.oninput = () => {
            simplexState.step = parseInt(slider.value, 10);
            renderSimplexStep();
        };
    }
}

function renderSimplexStep() {
    const container = document.getElementById(simplexState.containerId);
    if (!container) return;

    const trace = simplexState.trace || {};
    const iterations = trace.iterations || [];
    const total = simplexSteps();
    const step = simplexState.step;

    let tableau;
    let basis;
    let variables;
    let entering = null;
    let leaving = null;
    let pivotRow = -1;
    let pivotCol = -1;

    if (step < iterations.length) {
        const iteration = iterations[step];
        tableau = iteration.tableau;
        basis = iteration.basis;
        variables = iteration.variables;
        entering = iteration.entering;
        leaving = iteration.leaving;
        pivotRow = iteration.pivot_row;
        pivotCol = iteration.pivot_col;
    } else {
        tableau = trace.final_tableau || [];
        basis = trace.final_basis || [];
        variables = iterations.length ? iterations[0].variables : ['x1', 'x2', 's1', 's2'];
    }
    if (!variables) variables = ['x1', 'x2', 's1', 's2'];

    const objective = tableau.length
        ? tableau[tableau.length - 1][tableau[tableau.length - 1].length - 1]
        : 0;

    let html = '<h4>Симплекс-таблица</h4>';
    html += `<input type="range" id="simplex-slider" min="0" max="${total - 1}" value="${step}" style="width:100%">`;
    html += '<table border="1" cellpadding="4" style="border-collapse:collapse">';
    html += '<thead><tr><th>Базис</th>';
    variables.forEach(variable => {
        html += `<th>${variable}</th>`;
    });
    html += '<th>RHS</th></tr></thead><tbody>';

    tableau.forEach((row, rowIndex) => {
        const label = rowIndex < basis.length ? basis[rowIndex] : 'Z';
        html += `<tr><td><b>${label}</b></td>`;
        row.forEach((cell, columnIndex) => {
            let style = '';
            if (rowIndex === pivotRow && columnIndex === pivotCol) {
                style = ' style="background:#ffd54f;font-weight:bold"';
            } else if (rowIndex === tableau.length - 1) {
                style = ' style="background:#f0f0f0"';
            }
            html += `<td${style}>${simplexFormat(cell)}</td>`;
        });
        html += '</tr>';
    });

    html += '</tbody></table>';
    html += `<p><b>Z = ${simplexFormat(objective)}</b>`;
    if (entering) html += ` | входящая: <b>${entering}</b>`;
    if (leaving) html += ` | выходящая: <b>${leaving}</b>`;
    if (!entering && step >= iterations.length) html += ' | оптимум достигнут';
    html += '</p>';
    html += `<p>Базис: [${basis.join(', ')}]</p>`;

    container.innerHTML = html;

    const label = document.getElementById('simplex-step-label');
    if (label) {
        label.innerText = step < iterations.length
            ? `Шаг ${step + 1} / ${total - 1}`
            : 'Финал';
    }

    const log = document.getElementById('trace-log');
    if (log) {
        log.innerText = `Итерация ${step < iterations.length ? step : 'финал'}. `
            + `Базис: ${basis.join(', ')}. Z = ${simplexFormat(objective)}.`
            + (entering ? ` Входящая: ${entering}, выходящая: ${leaving}.` : '');
    }

    const slider = document.getElementById('simplex-slider');
    if (slider) {
        slider.value = String(step);
        slider.oninput = () => {
            simplexState.step = parseInt(slider.value, 10);
            renderSimplexStep();
        };
    }
}

function renderSimplexTrace(trace, containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const iterations = (trace && trace.iterations) || [];
    let text = '';

    iterations.forEach(iteration => {
        text += `--- Итерация ${iteration.iteration}: базис [${iteration.basis.join(', ')}], `;
        text += `входящая ${iteration.entering}, выходящая ${iteration.leaving}, `;
        text += `Z = ${simplexFormat(iteration.objective)} ---\n`;
        iteration.tableau.forEach(row => {
            text += row.map(simplexFormat).join('\t') + '\n';
        });
        text += '\n';
    });

    if (trace && trace.final_tableau) {
        text += `--- Финал: базис [${(trace.final_basis || []).join(', ')}] ---\n`;
        trace.final_tableau.forEach(row => {
            text += row.map(simplexFormat).join('\t') + '\n';
        });
    }

    container.innerText = text;
}
