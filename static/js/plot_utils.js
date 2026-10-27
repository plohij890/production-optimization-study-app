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
            line: { dash: 'dash', color: 'gray', width: 1 }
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
            fill: 'toself',
            fillcolor: 'rgba(37,99,235,0.10)',
            line: { color: 'rgba(37,99,235,0.5)', width: 1 }
        });
    }
    return traces.concat(buildConstraintTraces(constraints));
}
