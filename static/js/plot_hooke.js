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
        marker: { color: 'orange' }
    });

    data.push({
        x: [start[0]],
        y: [start[1]],
        mode: 'markers',
        name: 'Старт',
        marker: { size: 10, color: 'blue' }
    });

    data.push({
        x: [result.result_x1],
        y: [result.result_x2],
        mode: 'markers',
        name: 'Оптимум',
        marker: { symbol: 'star', size: 15, color: 'red' }
    });

    Plotly.newPlot(containerId, data, {
        title: 'Траектория Хука-Дживса',
        xaxis: { title: 'x1' },
        yaxis: { title: 'x2' },
        showlegend: true
    }, { responsive: true });
}
