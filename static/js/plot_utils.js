const PLOT_PALETTE = {
    grid: '#3B82F6',
    hooke: '#F59E0B',
    simplex: '#A855F7',
    reference: '#22C55E',
    optimum: '#EF4444',
    regionFill: 'rgba(59,130,246,0.14)',
    regionLine: 'rgba(59,130,246,0.55)'
};

function plotTheme() {
    const styles = getComputedStyle(document.documentElement);
    const read = (name, fallback) => styles.getPropertyValue(name).trim() || fallback;
    return {
        background: read('--bg-secondary', '#F9FAFB'),
        text: read('--text', '#111827'),
        border: read('--border', '#E5E7EB'),
        muted: read('--text-muted', '#6B7280')
    };
}

function plotLayout(title) {
    const theme = plotTheme();
    return {
        title: { text: title, font: { color: theme.text } },
        paper_bgcolor: theme.background,
        plot_bgcolor: theme.background,
        font: { color: theme.text },
        hoverlabel: {
            bgcolor: theme.background,
            bordercolor: theme.border,
            font: { color: theme.text }
        },
        legend: { font: { color: theme.text } },
        xaxis: {
            title: 'x1',
            gridcolor: theme.border,
            zerolinecolor: theme.border,
            linecolor: theme.border,
            tickfont: { color: theme.text }
        },
        yaxis: {
            title: 'x2',
            gridcolor: theme.border,
            zerolinecolor: theme.border,
            linecolor: theme.border,
            tickfont: { color: theme.text }
        },
        showlegend: true
    };
}

function plotConfig() {
    return {
        responsive: true,
        displaylogo: false,
        modebar: {
            bgcolor: 'rgba(0,0,0,0)',
            color: '#9CA3AF',
            activecolor: '#2563EB'
        }
    };
}

function applyPlotTheme(element) {
    if (!element || !element.data || !element.layout) return;
    const theme = plotTheme();

    const update = {
        paper_bgcolor: theme.background,
        plot_bgcolor: theme.background,
        'font.color': theme.text,
        'title.font.color': theme.text,
        'legend.font.color': theme.text,
        'hoverlabel.bgcolor': theme.background,
        'hoverlabel.bordercolor': theme.border,
        'hoverlabel.font.color': theme.text
    };

    ['xaxis', 'yaxis'].forEach(axis => {
        update[`${axis}.gridcolor`] = theme.border;
        update[`${axis}.zerolinecolor`] = theme.border;
        update[`${axis}.linecolor`] = theme.border;
        update[`${axis}.title.font.color`] = theme.text;
        update[`${axis}.tickfont.color`] = theme.text;
    });

    Plotly.relayout(element, update);

    const constraintIndexes = [];
    element.data.forEach((trace, index) => {
        if (trace.meta === 'constraint') constraintIndexes.push(index);
    });
    if (constraintIndexes.length) {
        Plotly.restyle(element, { 'line.color': theme.muted }, constraintIndexes);
    }
}

function refreshPlotThemes() {
    document.querySelectorAll('.js-plotly-plot').forEach(applyPlotTheme);
}

function plotLineIntersection(line1, line2) {
    const det = line1.a1 * line2.a2 - line2.a1 * line1.a2;
    if (Math.abs(det) < 1e-12) return null;
    const x1 = (line1.b * line2.a2 - line2.b * line1.a2) / det;
    const x2 = (line1.a1 * line2.b - line2.a1 * line1.b) / det;
    if (!isFinite(x1) || !isFinite(x2)) return null;
    return [x1, x2];
}

function buildFeasibleRegion(constraints) {
    if (!constraints || !constraints.length) return null;

    const lines = constraints.map(item => ({ a1: +item.a1, a2: +item.a2, b: +item.b }));
    lines.push({ a1: 1, a2: 0, b: 0 });
    lines.push({ a1: 0, a2: 1, b: 0 });

    const points = [];
    for (let i = 0; i < lines.length; i += 1) {
        for (let j = i + 1; j < lines.length; j += 1) {
            const point = plotLineIntersection(lines[i], lines[j]);
            if (point) points.push(point);
        }
    }

    const eps = 1e-6;
    const feasible = points.filter(([x1, x2]) => {
        if (x1 < -eps || x2 < -eps) return false;
        return constraints.every(item => (+item.a1) * x1 + (+item.a2) * x2 <= (+item.b) + eps);
    });
    if (feasible.length < 3) return null;

    const cx = feasible.reduce((sum, point) => sum + point[0], 0) / feasible.length;
    const cy = feasible.reduce((sum, point) => sum + point[1], 0) / feasible.length;
    feasible.sort((a, b) => Math.atan2(a[1] - cy, a[0] - cx) - Math.atan2(b[1] - cy, b[0] - cx));

    const x = feasible.map(point => point[0]);
    const y = feasible.map(point => point[1]);
    x.push(x[0]);
    y.push(y[0]);
    return { x, y };
}

function buildConstraintTraces(constraints) {
    const traces = [];
    const theme = plotTheme();

    (constraints || []).forEach((constraint, index) => {
        const a1 = +constraint.a1;
        const a2 = +constraint.a2;
        const b = +constraint.b;
        const name = constraint.name || `Ограничение ${index + 1}`;
        let x;
        let y;

        if (a1 > 0 && a2 > 0) {
            x = [0, b / a1];
            y = [b / a2, 0];
        } else if (a1 > 0) {
            x = [b / a1, b / a1];
            y = [0, b / a1];
        } else if (a2 > 0) {
            x = [0, b / a2];
            y = [b / a2, b / a2];
        } else {
            return;
        }

        traces.push({
            x, y,
            mode: 'lines',
            name,
            meta: 'constraint',
            line: { dash: 'dash', color: theme.muted, width: 1 }
        });
    });

    return traces;
}

function addFeasibleArea(traces, coeffs) {
    const constraints = (coeffs && coeffs.constraints) || [];
    const region = buildFeasibleRegion(constraints);
    if (region) {
        traces.push({
            x: region.x,
            y: region.y,
            mode: 'lines',
            type: 'scatter',
            name: 'Допустимая область',
            meta: 'region',
            fill: 'toself',
            fillcolor: PLOT_PALETTE.regionFill,
            line: { color: PLOT_PALETTE.regionLine, width: 1 }
        });
    }
    return traces.concat(buildConstraintTraces(constraints));
}
