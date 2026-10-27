async function apiRequest(url, method='GET', data=null) {
    const options = { method, headers: {'Content-Type': 'application/json'} };
    if (data) options.body = JSON.stringify(data);
    const response = await fetch(url, options);
    return response.json();
}

async function solveGrid(data) { return apiRequest('/api/solve/grid', 'POST', data); }
async function solveHooke(data) { return apiRequest('/api/solve/hooke', 'POST', data); }
async function compare(data) { return apiRequest('/api/compare', 'POST', data); }
async function getHistory() { return apiRequest('/api/history', 'GET'); }
async function getRun(id) { return apiRequest(`/api/history/${id}`, 'GET'); }
async function loadRun(id) { return apiRequest(`/api/history/${id}/load`, 'POST'); }
async function deleteRun(id) {
    const response = await fetch(`/api/history/${id}`, { method: 'DELETE' });
    return response.ok;
}
