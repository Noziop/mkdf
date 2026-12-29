const HistorySection = {
    template: `
        <div class="tab-content active">
            <h2>History</h2>
            <p class="muted" v-if="loaded && !items.length">No project created from this interface yet.</p>
            <table class="history-table" v-if="items.length">
                <thead><tr><th>When</th><th>Name</th><th>Kind</th><th>Location</th></tr></thead>
                <tbody>
                    <tr v-for="item in items" :key="item.id">
                        <td>{{ item.created_at.replace('T', ' ') }}</td>
                        <td>{{ item.name }}</td>
                        <td>{{ item.template }}</td>
                        <td class="path" :class="{ gone: !item.exists }" :title="item.exists ? '' : 'This path no longer exists'">{{ item.path }}</td>
                    </tr>
                </tbody>
            </table>
            <button v-if="items.length" @click="clear"><i class="fas fa-trash"></i> Clear history</button>
            <p class="hint" v-if="items.length">Clearing the history never deletes the projects.</p>
        </div>
    `,
    data() {
        return { items: [], loaded: false };
    },
    computed: { tick() { return MkdfStore.historyTick; } },
    watch: { tick() { this.refresh(); } },
    mounted() { this.refresh(); },
    methods: {
        async refresh() {
            try {
                const response = await fetch('/api/history');
                this.items = (await response.json()).history;
            } catch (error) {
                this.items = [];
            }
            this.loaded = true;
        },
        async clear() {
            if (!confirm('Clear the history list? The projects themselves are not deleted.')) return;
            await fetch('/api/history', { method: 'DELETE' });
            this.refresh();
        }
    }
};
