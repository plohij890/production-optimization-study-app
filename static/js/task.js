// Логика вкладки «Задача»: построение модели и переход к решению.
document.addEventListener('DOMContentLoaded', () => {
    restoreTaskForm();
    const goBtn = document.getElementById('go-solve-btn');
    if (goBtn) goBtn.addEventListener('click', goToSolve);
});

// Переход на вкладку «Решатель» с сохранением построенной модели.
async function goToSolve() {
    if (getInputMode() === 'human') {
        // Строим модель, если ещё не построена (buildModel сам сохранит coeffs).
        const coeffs = currentCoeffs || await buildModel();
        if (!coeffs) return;
        window.location.href = '/solve';
        return;
    }
    // Профессиональный ввод: берём c1, c2 (ограничения — по умолчанию).
    const coeffs = {
        c1: parseFloat(document.getElementById('c1').value),
        c2: parseFloat(document.getElementById('c2').value)
    };
    saveTaskCoeffs(coeffs, { mode: 'expert' });
    window.location.href = '/solve';
}

// Восстанавливает ранее введённые данные при возврате на вкладку.
function restoreTaskForm() {
    const meta = (typeof loadTaskMeta === 'function') ? loadTaskMeta() : null;
    if (!meta) return;

    if (meta.mode === 'expert') {
        const radio = document.querySelector('input[name="mode"][value="expert"]');
        if (radio) radio.checked = true;
        if (typeof toggleMode === 'function') toggleMode();
        return;
    }

    const human = meta.human;
    if (!human) return;

    if (human.product1_name != null) document.getElementById('p1-name').value = human.product1_name;
    if (human.product2_name != null) document.getElementById('p2-name').value = human.product2_name;
    if (human.c1 != null) document.getElementById('h-c1').value = human.c1;
    if (human.c2 != null) document.getElementById('h-c2').value = human.c2;

    const container = document.getElementById('resources');
    if (container && Array.isArray(human.resources)) {
        container.innerHTML = '';
        human.resources.forEach(r => addResourceRow(r.name, r.unit, r.available, r.usage1, r.usage2));
    }
}
