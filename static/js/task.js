document.addEventListener('DOMContentLoaded', () => {
    restoreTaskForm();
    const goButton = document.getElementById('go-solve-btn');
    if (goButton) goButton.addEventListener('click', goToSolve);

    document.querySelectorAll('input[name="objective"]').forEach(radio => {
        radio.addEventListener('change', () => {
            if (!radio.checked) return;
            const objective = getTaskObjective();
            const coeffs = loadTaskCoeffs();
            if (coeffs) {
                coeffs.objective = objective;
                saveTaskCoeffs(coeffs);
            }
            const meta = loadTaskMeta();
            if (meta && meta.human) {
                meta.human.objective = objective;
                saveTaskCoeffs(null, meta);
                if (typeof buildModel === 'function') buildModel();
            }
        });
    });
});

async function goToSolve() {
    const coeffs = await buildModel();
    if (coeffs) window.location.href = '/solve';
}

function setFormValue(id, value) {
    const element = document.getElementById(id);
    if (element && value != null) element.value = value;
}

function restoreTaskForm() {
    const coeffs = loadTaskCoeffs();
    if (coeffs) setTaskObjective(coeffs.objective);

    const meta = loadTaskMeta();
    if (!meta || !meta.human) return;

    const human = meta.human;
    if (!coeffs) setTaskObjective(human.objective || 'max');
    setFormValue('h-c1', human.c1);
    setFormValue('h-c2', human.c2);

    const resources = human.resources || [];
    resources.forEach((resource, index) => {
        setFormValue(`res-${index}-avail`, resource.available);
        setFormValue(`res-${index}-u1`, resource.usage1);
        setFormValue(`res-${index}-u2`, resource.usage2);
    });

    if (meta.model && meta.model.latex) {
        renderModelPreview(meta.model.latex, meta.model.model_text);
    } else if (typeof buildModel === 'function') {
        buildModel();
    }
}
