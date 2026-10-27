function renderGridPlot(result, containerId) {
    const trace = result.trace;
    const data = [
        {
            x: trace.all_points.filter(p => p.feasible).map(p => p.x1),
            y: trace.all_points.filter(p => p.feasible).map(p => p.x2),
            mode: 'markers', type: 'scatter', name: 'Допустимые', marker: {size: 4, color: 'blue'}
        },
        {
            x: trace.all_points.filter(p => !p.feasible).map(p => p.x1),
            y: trace.all_points.filter(p => !p.feasible).map(p => p.x2),
            mode: 'markers', type: 'scatter', name: 'Недопустимые', marker: {size: 3, color: 'gray', opacity: 0.3}
        },
        {
            x: [800], y: [200], mode: 'markers', type: 'scatter', name: 'Эталон (800, 200)',
            marker: {size: 15, color: 'green', symbol: 'diamond'}
        },
        {
            x: [result.best_point[0]], y: [result.best_point[1]], mode: 'markers', type: 'scatter', name: 'Оптимум',
            marker: {size: 15, color: 'red', symbol: 'star'}
        }
    ];
    const layout = {
        title: "Метод сетки",
        xaxis: {title: "x1 (усилители)"},
        yaxis: {title: "x2 (приёмники)"},
        showlegend: true
    };
    Plotly.newPlot(containerId, data, layout, {responsive: true});
}

function animateGrid(result, containerId) {
    // Basic implementation for animation
    console.log("Animate grid");
}
