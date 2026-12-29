// State shared by the components: what the server offers (forms are built from it) and a history refresh counter.
const MkdfStore = Vue.reactive({
    options: null,
    loadError: null,
    historyTick: 0
});

async function loadOptions() {
    try {
        const response = await fetch('/api/options');
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        MkdfStore.options = await response.json();
    } catch (error) {
        MkdfStore.loadError = `Could not load the options from the server: ${error}`;
    }
}

async function postJson(url, body) {
    const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });
    return response.json();
}
