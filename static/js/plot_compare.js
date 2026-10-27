function renderComparePlot(compareResult, containerId) {
    const STYLES = {
        grid: { name: 'Метод сетки', color: 'blue' },
        hooke: { name: 'Хук-Дживс', color: 'orange' },
        simplex: { name: 'Симплекс', color: 'purple' }
    };

    const data = [];
    const titleParts = [];

    ['grid', 'hooke', 'simplex'].forEach(m => {
        if (!compareResult[m]) return;
        data.push({
            x: [compareResult[m].x1],
            y: [compareResult[m].x2],
            mode: 'markers',
            type: 'scatter',
            name: STYLES[m].name,
            marker: { symbol: 'star', size: 15, color: STYLES[m].color }
        });
        titleParts.push(`${STYLES[m].name}=${compareResult[m].F.toFixed(1)}`);
    });

    // Эталонная точка.
    data.push({
        x: [800],
        y: [200],
        mode: 'markers',
        type: 'scatter',
        name: 'Эталон (800, 200)',
        marker: { symbol: 'diamond', size: 12, color: 'green' }
    });

    // Область ограничений: x1+2x2=1200, x1+4x2=1600
    const x_vals = [0, 1600];
    data.push({ x: x_vals, y: x_vals.map(x => (1200 - x) / 2), name: 'x1+2x2=1200', mode: 'lines', line: { dash: 'dash', color: 'gray' } });
    data.push({ x: x_vals, y: x_vals.map(x => (1600 - x) / 4), name: 'x1+4x2=1600', mode: 'lines', line: { dash: 'dash', color: 'gray' } });

    Plotly.newPlot(containerId, data, {
        title: 'Сравнение методов' + (titleParts.length ? ' (F: ' + titleParts.join(', ') + ')' : '')
    });
}
