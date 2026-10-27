function exportPlotAsPng(containerId, filename) {
    Plotly.toImage(containerId, {format: 'png', width: 1200, height: 800})
      .then(dataUrl => {
        const a = document.createElement('a');
        a.href = dataUrl; a.download = filename; a.click();
      });
}
