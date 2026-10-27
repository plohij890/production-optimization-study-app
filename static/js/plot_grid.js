function renderGridPlot(result, containerId, coeffs) {
    const trace = result.trace;
    const theme = plotTheme();
    const data = addFeasibleArea([], coeffs);
    const feasible = trace.all_points.filter(point => point.feasible);
    const infeasible = trace.all_points.filter(point => !point.feasible);

    data.push({
        x: feasible.map(point => point.x1),
        y: feasible.map(point => point.x2),
        mode: 'markers',
        type: 'scatter',
        name: 'Допустимые точки',
        marker: { size: 4, color: PLOT_PALETTE.grid }
    });

    data.push({
        x: infeasible.map(point => point.x1),
        y: infeasible.map(point => point.x2),
        mode: 'markers',
        type: 'scatter',
        name: 'Недопустимые точки',
        marker: { size: 3, color: theme.muted, opacity: 0.35 }
    });

    data.push({
        x: [result.best_point[0]],
        y: [result.best_point[1]],
        mode: 'markers',
        type: 'scatter',
        name: 'Оптимум',
        marker: { size: 15, color: PLOT_PALETTE.optimum, symbol: 'star' }
    });

    Plotly.newPlot(containerId, data, plotLayout('Метод сетки'), plotConfig());
}
