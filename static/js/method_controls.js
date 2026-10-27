const METHOD_LABELS = {
    simplex: 'Симплекс-метод',
    grid: 'Метод сетки',
    hooke: 'Метод Хука-Дживса'
};

function getMethod() {
    const element = document.getElementById('method-current');
    return element ? element.value : 'simplex';
}

function updateMethodParams() {
    const method = getMethod();
    const gridParams = document.getElementById('grid-params');
    const hookeParams = document.getElementById('hooke-params');
    const simplexParams = document.getElementById('simplex-params');

    if (gridParams) gridParams.style.display = method === 'grid' ? 'block' : 'none';
    if (hookeParams) hookeParams.style.display = method === 'hooke' ? 'block' : 'none';
    if (simplexParams) simplexParams.style.display = method === 'simplex' ? 'block' : 'none';

    document.dispatchEvent(new CustomEvent('methodchange', { detail: { method } }));
}

function setMethod(method) {
    const element = document.getElementById('method-current');
    if (element) element.value = method;
    document.querySelectorAll('#method-tabs .tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.method === method);
    });
    updateMethodParams();
}

function readNumber(id) {
    const element = document.getElementById(id);
    return element ? parseFloat(element.value) : NaN;
}

function collectMethodParams(method = getMethod()) {
    if (method === 'grid') {
        return { h: readNumber('h') };
    }
    if (method === 'hooke') {
        return {
            x0: [readNumber('x1_0'), readNumber('x2_0')],
            h0: readNumber('h0'),
            alpha: readNumber('alpha'),
            eps: readNumber('eps')
        };
    }
    return {};
}

function initMethodTabs() {
    document.querySelectorAll('#method-tabs .tab').forEach(tab => {
        tab.addEventListener('click', () => setMethod(tab.dataset.method));
    });
    setMethod(getMethod());
}
