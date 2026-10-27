document.addEventListener('DOMContentLoaded', async () => {
    const runId = window.location.pathname.split('/').pop();
    const response = await fetch(`/api/history/${runId}`);
    const run = await response.json();

    if (run.method === 'grid') {
        renderGridPlot(run, 'plot');
    } else if (run.method === 'hooke') {
        renderHookePlot(run, 'plot');
    } else if (run.method === 'simplex') {
        // Для симплекс-метода: график, пошаговые таблицы и полный лог итераций.
        renderSimplexPlot(run, 'plot');
        renderSimplexTable(run.trace, 'simplex-table');
        renderSimplexTrace(run.trace, 'trace-log');
        const controls = document.getElementById('simplex-controls');
        if (controls) controls.style.display = 'block';
    } else {
        renderGridPlot(run, 'plot');
    }

    if (run.method !== 'simplex') {
        const log = document.getElementById('trace-log');
        if (log) log.innerText = JSON.stringify(run.trace, null, 2);
    }

    document.getElementById('export-csv').onclick = () => window.location.href = `/api/export/${runId}.csv`;
    document.getElementById('export-json').onclick = () => window.location.href = `/api/export/${runId}.json`;
    document.getElementById('export-png').onclick = () => exportPlotAsPng('plot', `run_${runId}.png`);
});
