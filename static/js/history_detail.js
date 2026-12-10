document.addEventListener('DOMContentLoaded', async () => {
    const runId = window.location.pathname.split('/').pop();

    let run;
    try {
        const response = await fetch(`/api/history/${runId}`);
        run = await response.json();

        if (!response.ok) {
            showError((run && run.error) || `Не удалось загрузить запуск (код ${response.status})`);
            return;
        }
    } catch (error) {
        showError('Не удалось загрузить запуск: ' + error.message);
        return;
    }

    const coeffs = run.coeffs || {};

    if (run.method === 'grid') {
        renderGridPlot(run, 'plot', coeffs);
    } else if (run.method === 'hooke') {
        renderHookePlot(run, 'plot', coeffs);
        renderHookeSteps(run.trace, 'hooke-steps');
    } else if (run.method === 'simplex') {
        run.coeffs = coeffs;
        renderSimplexPlot(run, 'plot');
        renderSimplexTable(run.trace, 'simplex-table');
        renderSimplexTrace(run.trace, 'trace-log');
        const controls = document.getElementById('simplex-controls');
        if (controls) controls.style.display = 'block';
    } else {
        renderGridPlot(run, 'plot', coeffs);
    }

    if (run.method === 'grid') {
        const log = document.getElementById('trace-log');
        if (log) log.innerText = JSON.stringify(run.trace, null, 2);
    }

    document.getElementById('export-csv').onclick = () => {
        window.location.href = `/api/export/${runId}.csv`;
    };
    document.getElementById('export-png').onclick = () => {
        exportPlotAsPng('plot', `run_${runId}.png`);
    };
    document.getElementById('export-pdf').onclick = () => {
        exportRunPdf(runId);
    };
});

function showError(message) {
    const plot = document.getElementById('plot');
    if (plot) {
        plot.innerHTML = `<p class="text-muted">${message}</p>`;
    }
    ['simplex-table', 'hooke-steps', 'trace-log'].forEach(id => {
        const element = document.getElementById(id);
        if (element) element.innerHTML = '';
    });
    ['export-csv', 'export-png', 'export-pdf'].forEach(id => {
        const button = document.getElementById(id);
        if (button) button.disabled = true;
    });
    const simplexControls = document.getElementById('simplex-controls');
    if (simplexControls) simplexControls.style.display = 'none';
    const hookeControls = document.getElementById('hooke-controls');
    if (hookeControls) hookeControls.style.display = 'none';
}
