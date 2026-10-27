(function() {
    const saved = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', saved);
})();

function setTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
    if (typeof refreshPlotThemes === 'function') refreshPlotThemes();
}

document.addEventListener('DOMContentLoaded', () => {
    const radios = document.querySelectorAll('input[name="theme"]');
    if (radios.length) {
        const current = localStorage.getItem('theme') || 'light';
        radios.forEach(r => {
            if (r.value === current) r.checked = true;
            r.addEventListener('change', e => {
                if (e.target.checked) setTheme(e.target.value);
            });
        });
    }
});
