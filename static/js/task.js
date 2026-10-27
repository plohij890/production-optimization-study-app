document.addEventListener('DOMContentLoaded', () => {
    restoreTaskForm();
    const goButton = document.getElementById('go-solve-btn');
    if (goButton) goButton.addEventListener('click', goToSolve);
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
    const meta = loadTaskMeta();
    if (!meta || !meta.human) return;

    const human = meta.human;
    setFormValue('h-c1', human.c1);
    setFormValue('h-c2', human.c2);

    const resources = human.resources || [];
    resources.forEach((resource, index) => {
        setFormValue(`res-${index}-avail`, resource.available);
        setFormValue(`res-${index}-u1`, resource.usage1);
        setFormValue(`res-${index}-u2`, resource.usage2);
    });
}
