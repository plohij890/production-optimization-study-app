function renderComparePlot(compareResult, containerId) {
    const styles = {
        grid: { name: 'Метод сетки', color: 'blue' },
        hooke: { name: 'Хук-Дживс', color: 'orange' },
        simplex: { name: 'Симплекс', color: 'purple' }
    };
    const comparison = compareResult.comparison || {};
    const coeffs = comparison.coeffs || {};

    const data = addFeasibleArea([], coeffs);
    const titleParts = [];

    ['grid', 'hooke', 'simplex'].forEach(method => {
        const summary = compareResult[method];
        if (!summary) return;
        data.push({
            x: [summary.x1],
            y: [summary.x2],
            mode: 'markers',
            type: 'scatter',
            name: styles[method].name,
            marker: { symbol: 'star', size: 15, color: styles[method].color }
        });
        titleParts.push(`${styles[method].name}: F = ${summary.F.toFixed(1)}`);
    });

    if (comparison.reference) {
        data.push({
            x: [comparison.reference.x1],
            y: [comparison.reference.x2],
            mode: 'markers',
            type: 'scatter',
            name: 'Точное решение (симплекс)',
            marker: { symbol: 'diamond', size: 12, color: 'green' }
        });
    }

    Plotly.newPlot(containerId, data, {
        title: titleParts.length ? `Сравнение методов (${titleParts.join(', ')})` : 'Сравнение методов',
        xaxis: { title: 'x1' },
        yaxis: { title: 'x2' },
        showlegend: true
    }, { responsive: true });
}
