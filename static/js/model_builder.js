function collectHumanData() {
    const value = id => parseFloat(document.getElementById(id).value);

    return {
        product1_name: 'корпус усилителя',
        product2_name: 'корпус приёмника',
        c1: value('h-c1'),
        c2: value('h-c2'),
        objective: typeof getTaskObjective === 'function' ? getTaskObjective() : 'max',
        resources: [
            {
                name: 'Время работы оборудования',
                unit: 'ч',
                available: value('res-0-avail'),
                usage1: value('res-0-u1'),
                usage2: value('res-0-u2')
            },
            {
                name: 'Специальный материал',
                unit: 'кг',
                available: value('res-1-avail'),
                usage1: value('res-1-u1'),
                usage2: value('res-1-u2')
            }
        ]
    };
}

function renderModelPreview(latex, modelText) {
    const element = document.getElementById('model-preview');
    if (!element) return;

    const tex = '\\begin{gathered}' + latex.split('\n').join(' \\\\ ') + '\\end{gathered}';
    element.innerHTML =
        '<div class="card">' +
        '<h4>Построенная модель</h4>' +
        '<div id="model-latex">\\[' + tex + '\\]</div>' +
        '<pre>' + (modelText || '') + '</pre>' +
        '<p>Модель построена. Нажмите «Перейти к решению».</p>' +
        '</div>';

    const target = document.getElementById('model-latex');
    if (window.MathJax && MathJax.typesetPromise && target) {
        MathJax.typesetPromise([target]).catch(error => console.error('MathJax error:', error));
    }
}

async function buildModel() {
    const human = collectHumanData();
    const numbers = [human.c1, human.c2]
        .concat(human.resources.flatMap(item => [item.available, item.usage1, item.usage2]));

    if (numbers.some(value => !Number.isFinite(value))) {
        alert('Заполните все числовые поля корректными числами.');
        return null;
    }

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

        renderModelPreview(data.latex, data.model_text);
        saveTaskCoeffs(data.coeffs, {
            human,
            model: { latex: data.latex, model_text: data.model_text }
        });
        return data.coeffs;
    } catch (error) {
        console.error(error);
        alert('Ошибка построения модели: ' + error.message);
        return null;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const buildButton = document.getElementById('build-btn');
    if (buildButton) buildButton.addEventListener('click', buildModel);
});
