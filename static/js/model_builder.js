let currentCoeffs = null;

function resourceRowTemplate(name, unit, available, usage1, usage2) {
    return `
        <div class="resource-row">
            <input type="text" class="res-name" value="${name}"
                   placeholder="Название ресурса">
            <input type="number" class="res-avail" value="${available}">
            <input type="text" class="res-unit" value="${unit}"
                   placeholder="ед. изм.">
            <input type="number" class="res-u1" value="${usage1}" step="0.01"
                   placeholder="расход на продукт 1">
            <input type="number" class="res-u2" value="${usage2}" step="0.01"
                   placeholder="расход на продукт 2">
            <button type="button" class="remove-res">✕</button>
        </div>
    `;
}

function addResourceRow(name = '', unit = '', available = '', usage1 = '', usage2 = '') {
    const container = document.getElementById('resources');
    if (!container) return;
    container.insertAdjacentHTML(
        'beforeend',
        resourceRowTemplate(name, unit, available, usage1, usage2)
    );
}

function getInputMode() {
    const checked = document.querySelector('input[name="mode"]:checked');
    return checked ? checked.value : 'human';
}

function toggleMode() {
    const mode = getInputMode();
    const humanForm = document.getElementById('human-form');
    const expertForm = document.getElementById('expert-form');
    const buildBtn = document.getElementById('build-btn');

    if (humanForm) humanForm.style.display = mode === 'human' ? 'block' : 'none';
    if (expertForm) expertForm.style.display = mode === 'expert' ? 'block' : 'none';
    if (buildBtn) buildBtn.style.display = mode === 'human' ? 'inline-block' : 'none';

    if (mode === 'expert') {
        const preview = document.getElementById('model-preview');
        if (preview) preview.innerHTML = '';
    }
}

function collectHumanData() {
    const rows = Array.from(document.querySelectorAll('#resources .resource-row'));
    const resources = rows.map(row => ({
        name: row.querySelector('.res-name').value,
        unit: row.querySelector('.res-unit').value,
        available: parseFloat(row.querySelector('.res-avail').value),
        usage1: parseFloat(row.querySelector('.res-u1').value),
        usage2: parseFloat(row.querySelector('.res-u2').value)
    }));

    return {
        product1_name: document.getElementById('p1-name').value,
        product2_name: document.getElementById('p2-name').value,
        c1: parseFloat(document.getElementById('h-c1').value),
        c2: parseFloat(document.getElementById('h-c2').value),
        resources
    };
}

function renderModelPreview(latex, modelText) {
    const element = document.getElementById('model-preview');
    if (!element) return;

    const tex = '\\begin{gathered}' + latex.split('\n').join(' \\\\ ') + '\\end{gathered}';
    element.innerHTML =
        '<h4>Построенная модель</h4>' +
        '<div id="model-latex">\\[' + tex + '\\]</div>' +
        '<pre>' + (modelText || '') + '</pre>' +
        '<p>Коэффициенты построены. Нажмите «Перейти к решению».</p>';

    const target = document.getElementById('model-latex');
    if (window.MathJax && MathJax.typesetPromise && target) {
        MathJax.typesetPromise([target]).catch(error => console.error('MathJax error:', error));
    }
}

async function buildModel() {
    const human = collectHumanData();

    try {
        const response = await fetch('/api/model/build', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(human)
        });
        const data = await response.json();

        if (!response.ok) {
            alert('Ошибка построения модели: ' + (data.error || 'неизвестно'));
            return null;
        }

        currentCoeffs = data.coeffs;
        renderModelPreview(data.latex, data.model_text);

        if (typeof saveTaskCoeffs === 'function') {
            saveTaskCoeffs(data.coeffs, { mode: 'human', human });
        }
        return currentCoeffs;
    } catch (error) {
        console.error(error);
        alert('Ошибка построения модели: ' + error.message);
        return null;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const resources = document.getElementById('resources');
    if (resources) {
        addResourceRow('время работы оборудования', 'ч', 24, 0.02, 0.04);
        addResourceRow('специальный материал', 'кг', 160, 0.1, 0.4);

        resources.addEventListener('click', event => {
            if (event.target.classList.contains('remove-res')) {
                const row = event.target.closest('.resource-row');
                if (row) row.remove();
            }
        });
    }

    document.querySelectorAll('input[name="mode"]').forEach(radio => {
        radio.addEventListener('change', toggleMode);
    });

    const addButton = document.getElementById('add-resource');
    if (addButton) {
        addButton.addEventListener('click', () => addResourceRow('', '', '', '', ''));
    }

    const buildButton = document.getElementById('build-btn');
    if (buildButton) buildButton.addEventListener('click', buildModel);

    toggleMode();
});
