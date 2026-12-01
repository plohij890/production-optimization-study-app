async function importSessionFile(input, target = 'solve') {
    const file = input && input.files ? input.files[0] : null;
    if (!file) {
        alert('Выберите CSV-файл сессии.');
        return;
    }

    // Сбрасываем поле, чтобы можно было повторно выбрать тот же файл.
    input.value = '';

    let text;
    try {
        text = await file.text();
    } catch (error) {
        alert('Не удалось прочитать файл: ' + error.message);
        return;
    }

    let data;
    try {
        const response = await fetch('/api/session/import', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ csv: text })
        });
        data = await response.json();
        if (!response.ok) {
            alert('Не удалось загрузить сессию: ' + (data.error || `код ${response.status}`));
            return;
        }
    } catch (error) {
        alert('Ошибка загрузки сессии: ' + error.message);
        return;
    }

    if (target === 'analysis') {
        sessionStorage.setItem('loadedAnalysisRun', JSON.stringify(data));
        window.location.href = '/analysis';
        return;
    }

    sessionStorage.setItem('loadedRun', JSON.stringify(data));
    window.location.href = '/solve';
}

document.addEventListener('DOMContentLoaded', () => {
    const input = document.getElementById('session-file');
    if (input) {
        input.addEventListener('change', () => {
            if (input.files && input.files[0]) importSessionFile(input, 'solve');
        });
    }

    const analysisInput = document.getElementById('analysis-session-file');
    if (analysisInput) {
        analysisInput.addEventListener('change', () => {
            if (analysisInput.files && analysisInput.files[0]) {
                importSessionFile(analysisInput, 'analysis');
            }
        });
    }
});
