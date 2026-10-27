function renderHookePlot(result, containerId) {
    const base = result.trace[0]?.from_point || [0, 0];
    const path = result.trace.map(it => it.to_point);
    const x = path.map(p => p[0]);
    const y = path.map(p => p[1]);

    const tracePath = {
        x: x,
        y: y,
        mode: 'lines+markers',
        name: 'Путь',
        marker: { color: 'orange' }
    };

    const startPoint = {
        x: [base[0]],
        y: [base[1]],
        mode: 'markers',
        name: 'Старт',
        marker: { size: 10, color: 'blue' }
    };

    const bestPoint = {
        x: [result.result_x1],
        y: [result.result_x2],
        mode: 'markers',
        name: 'Best',
        marker: { symbol: 'star', size: 15, color: 'red' }
    };

    const target = {
        x: [800],
        y: [200],
        mode: 'markers',
        name: 'Target',
        marker: { symbol: 'diamond', size: 12, color: 'green' }
    };

    Plotly.newPlot(containerId, [tracePath, startPoint, bestPoint, target], { title: 'Траектория Hooke-Jeeves' });
}
