const PatternCreator = {
    components: { 'publish-options': PublishOptions, 'result-box': ResultBox },
    template: `
        <div class="tab-content active">
            <h2>Pattern Creator</h2>
            <div class="form-group">
                <label for="pattern-input">Pattern:</label>
                <input type="text" id="pattern-input" v-model="patternInput" @input="previewPattern" placeholder="e.g., myapp/{src/,docs/,README.md}">
                <div class="hint">A trailing / makes a folder. Nothing that already exists is touched.</div>
            </div>
            <div class="form-group">
                <label>Preview:</label>
                <pre class="tree-preview">{{ patternPreview }}</pre>
            </div>
            <publish-options :form="form" :project="false" :repo="true"></publish-options>
            <button @click="createPattern" :disabled="busy || !patternInput"><i class="fas fa-plus-circle"></i> Create</button>
            <result-box :result="result"></result-box>
        </div>
    `,
    data() {
        return {
            patternInput: '',
            patternPreview: '',
            form: { base_path: MkdfStore.options ? MkdfStore.options.default_base_path : '', git: false, github: false, public: false, org: '' },
            busy: false,
            result: null
        };
    },
    watch: {
        'store.options'(options) {
            if (options && !this.form.base_path) this.form.base_path = options.default_base_path;
        }
    },
    computed: { store() { return MkdfStore; } },
    methods: {
        async previewPattern() {
            if (!this.patternInput) { this.patternPreview = ''; return; }
            try {
                const data = await postJson('/preview_pattern', { pattern: this.patternInput });
                this.patternPreview = data.success ? data.tree : `Error: ${data.error}`;
            } catch (error) {
                this.patternPreview = `Error fetching preview: ${error}`;
            }
        },
        async createPattern() {
            this.busy = true;
            try {
                this.result = await postJson('/create_pattern', { ...this.form, pattern: this.patternInput });
                if (this.result.success) MkdfStore.historyTick++;
            } catch (error) {
                this.result = { success: false, message: `Error creating project: ${error}` };
            }
            this.busy = false;
        }
    }
};
