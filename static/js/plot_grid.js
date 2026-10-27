function renderGridPlot(result, containerId, coeffs) {
    const trace = result.trace;
    const data = addFeasibleArea([], coeffs);

    data.push({
        x: trace.all_points.filter(point => point.feasible).map(point => point.x1),
        y: trace.all_points.filter(point => point.feasible).map(point => point.x2),
        mode: 'markers',
        type: 'scatter',
        name: 'Допустимые точки',
        marker: { size: 4, color: 'blue' }
    });

    data.push({
        x: trace.all_points.filter(point => !point.feasible).map(point => point.x1),
        y: trace.all_points.filter(point => !point.feasible).map(point => point.x2),
        mode: 'markers',
        type: 'scatter',
        name: 'Недопустимые точки',
        marker: { size: 3, color: 'gray', opacity: 0.3 }
    });

    data.push({
        x: [result.best_point[0]],
        y: [result.best_point[1]],
        mode: 'markers',
        type: 'scatter',
        name: 'Оптимум',
        marker: { size: 15, color: 'red', symbol: 'star' }
    });

    Plotly.newPlot(containerId, data, {
        title: 'Метод сетки',
        xaxis: { title: 'x1' },
        yaxis: { title: 'x2' },
        showlegend: true
    }, { responsive: true });
}
