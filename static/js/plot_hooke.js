const hookeState = {
    trace: [],
    points: [],
    step: 0,
    plotId: 'plot',
    currentTraceIndex: null
};

function hookeStepPoints(trace) {
    const points = [];
    if (!trace.length) return points;

    const first = trace[0];
    if (first.from_point) {
        points.push({
            x1: first.from_point[0],
            x2: first.from_point[1],
            F: first.value_before
        });
    }

    trace.forEach(item => {
        if (!item.to_point) return;
        const x1 = item.to_point[0];
        const x2 = item.to_point[1];
        const last = points[points.length - 1];
        if (!last || Math.abs(last.x1 - x1) > 1e-9 || Math.abs(last.x2 - x2) > 1e-9) {
            points.push({ x1, x2, F: item.value_after });
        }
    });

    return points;
}

function hookeFormat(value) {
    if (value == null || Number.isNaN(value)) return '—';
    return Number(value).toFixed(2);
}

function renderHookePlot(result, containerId, coeffs) {
    const trace = result.trace || [];
    const start = (trace[0] && trace[0].from_point) || [0, 0];
    const path = trace.map(item => item.to_point);

    const data = addFeasibleArea([], coeffs);

    data.push({
        x: path.map(point => point[0]),
        y: path.map(point => point[1]),
        mode: 'lines+markers',
        name: 'Траектория поиска',
        line: { color: PLOT_PALETTE.hooke, width: 2 },
        marker: { color: PLOT_PALETTE.hooke }
    });

    data.push({
        x: [start[0]],
        y: [start[1]],
        mode: 'markers',
        name: 'Старт',
        marker: { size: 10, color: PLOT_PALETTE.grid }
    });

    data.push({
        x: [result.result_x1],
        y: [result.result_x2],
        mode: 'markers',
        name: 'Оптимум',
        marker: { symbol: 'star', size: 15, color: PLOT_PALETTE.optimum }
    });

    hookeState.currentTraceIndex = data.length;
    data.push({
        x: [start[0]],
        y: [start[1]],
        mode: 'markers',
        name: 'Текущий шаг',
        marker: { symbol: 'circle', size: 13, color: PLOT_PALETTE.simplex }
    });
    hookeState.plotId = containerId;

    Plotly.newPlot(containerId, data, plotLayout('Траектория Хука-Дживса'), plotConfig());
}

function renderHookeSteps(trace, containerId) {
    hookeState.trace = trace || [];
    hookeState.points = hookeStepPoints(hookeState.trace);
    hookeState.step = 0;
    hookeState.containerId = containerId || 'hooke-steps';
    wireHookeControls();
    renderHookeStep();
}

function wireHookeControls() {
    const prev = document.getElementById('hooke-prev');
    const next = document.getElementById('hooke-next');

    if (prev) {
        prev.onclick = () => {
            if (hookeState.step > 0) {
                hookeState.step -= 1;
                renderHookeStep();
            }
        };
    }
    if (next) {
        next.onclick = () => {
            if (hookeState.step < hookeState.points.length - 1) {
                hookeState.step += 1;
                renderHookeStep();
            }
        };
    }
}

function renderHookeStep() {
    const container = document.getElementById(hookeState.containerId);
    if (!container) return;

    const controls = document.getElementById('hooke-controls');
    const points = hookeState.points;
    const total = points.length;

    if (!total) {
        container.innerHTML = '';
        if (controls) controls.style.display = 'none';
        return;
    }

    const step = hookeState.step;
    const point = points[step];

    let html = '<h4>Шаги поиска</h4>';
    html += `<input type="range" id="hooke-slider" min="0" max="${total - 1}" value="${step}" style="width:100%">`;
    html += `<p><b>Шаг ${step + 1} из ${total}</b>: `
        + `x1 = ${hookeFormat(point.x1)} | `
        + `x2 = ${hookeFormat(point.x2)} | `
        + `F = ${hookeFormat(point.F)}</p>`;
    container.innerHTML = html;

    if (controls) controls.style.display = 'block';

    const label = document.getElementById('hooke-step-label');
    if (label) label.innerText = `Шаг ${step + 1} / ${total}`;

    const slider = document.getElementById('hooke-slider');
    if (slider) {
        slider.oninput = () => {
            hookeState.step = parseInt(slider.value, 10);
            renderHookeStep();
        };
    }

    const plot = document.getElementById(hookeState.plotId);
    if (plot && plot.data && hookeState.currentTraceIndex != null) {
        Plotly.restyle(hookeState.plotId, {
            x: [[point.x1]],
            y: [[point.x2]]
        }, [hookeState.currentTraceIndex]);
    }
}
