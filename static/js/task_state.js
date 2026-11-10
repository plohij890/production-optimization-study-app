const TASK_COEFFS_KEY = 'taskCoeffs';
const TASK_META_KEY = 'taskMeta';

function saveTaskCoeffs(coeffs, meta) {
    if (coeffs) sessionStorage.setItem(TASK_COEFFS_KEY, JSON.stringify(coeffs));
    if (meta) sessionStorage.setItem(TASK_META_KEY, JSON.stringify(meta));
}

function loadTaskCoeffs() {
    const raw = sessionStorage.getItem(TASK_COEFFS_KEY);
    return raw ? JSON.parse(raw) : null;
}

function loadTaskMeta() {
    const raw = sessionStorage.getItem(TASK_META_KEY);
    return raw ? JSON.parse(raw) : null;
}

function getTaskObjective() {
    const checked = document.querySelector('input[name="objective"]:checked');
    return checked && checked.value === 'min' ? 'min' : 'max';
}

function setTaskObjective(value) {
    const objective = value === 'min' ? 'min' : 'max';
    const radio = document.querySelector(
        `input[name="objective"][value="${objective}"]`);
    if (radio) radio.checked = true;
}

function formatTaskNumber(value) {
    const number = Number(value);
    if (!Number.isFinite(number)) return String(value);
    if (Math.abs(number - Math.round(number)) < 1e-9) return String(Math.round(number));
    return String(Math.round(number * 10000) / 10000);
}

function renderTaskSummary(coeffs, containerId = 'task-summary') {
    const element = document.getElementById(containerId);
    if (!element) return;

    if (!coeffs) {
        element.innerHTML = '<h3>Текущая задача</h3>'
            + '<p>Задача не задана. Перейдите на вкладку <a href="/task">Задача</a> '
            + 'и заполните исходные данные.</p>';
        return;
    }

    const list = coeffs.constraints || [];
    const constraints = list.length
        ? '<ul>' + list.map((item, index) => {
            const label = item.name
                ? item.name + (item.unit ? ', ' + item.unit : '')
                : `Ресурс ${index + 1}`;
            return `<li>${label}: ${formatTaskNumber(item.a1)}·x1 + `
                + `${formatTaskNumber(item.a2)}·x2 ≤ ${formatTaskNumber(item.b)}</li>`;
        }).join('') + '</ul>'
        : '<p class="text-muted">Используются ограничения по умолчанию: '
            + '0.02·x1 + 0.04·x2 ≤ 24, 0.1·x1 + 0.4·x2 ≤ 160.</p>';

    const direction = coeffs.objective === 'min' ? 'min' : 'max';
    element.innerHTML = `<h3>Текущая задача</h3>
        <p>Целевая функция: F = ${formatTaskNumber(coeffs.c1)}·x1 + `
        + `${formatTaskNumber(coeffs.c2)}·x2 → ${direction}</p>
        <p>Ограничения:</p>${constraints}
        <p><a href="/task">Изменить задачу</a></p>`;
}
