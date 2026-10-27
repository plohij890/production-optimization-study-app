// Общее состояние задачи между страницами («Задача» → «Решатель»).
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
