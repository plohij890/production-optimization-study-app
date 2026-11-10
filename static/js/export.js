function exportPlotAsPng(containerId, filename) {
    Plotly.toImage(containerId, {format: 'png', width: 1200, height: 800})
      .then(dataUrl => {
        const a = document.createElement('a');
        a.href = dataUrl; a.download = filename; a.click();
      });
}

async function exportRunPdf(runId) {
    if (!runId) {
        alert('Сначала выполните расчёт: сохранять в PDF пока нечего.');
        return;
    }

    let plotBase64 = null;
    const plot = document.getElementById('plot');
    if (plot && plot.data) {
        try {
            plotBase64 = await Plotly.toImage('plot', {
                format: 'png', width: 1000, height: 650
            });
        } catch (error) {
            plotBase64 = null;
        }
    }

    try {
        const response = await fetch('/api/export/pdf', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ run_id: Number(runId), plot_base64: plotBase64 })
        });

        if (!response.ok) {
            let message = `код ${response.status}`;
            try {
                const data = await response.json();
                if (data && data.error) message = data.error;
            } catch (error) {
                // ответ не в формате JSON — оставляем код ошибки
            }
            alert('PDF недоступен: ' + message);
            return;
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `run_${runId}.pdf`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (error) {
        alert('Ошибка экспорта PDF: ' + error.message);
    }
}
