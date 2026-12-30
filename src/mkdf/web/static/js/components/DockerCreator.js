const DockerCreator = {
    components: { 'publish-options': PublishOptions, 'result-box': ResultBox },
    template: `
        <div class="tab-content active">
            <h2>Docker Combos</h2>
            <div class="form-group">
                <label for="docker-project-name">Project Name:</label>
                <input type="text" id="docker-project-name" v-model="form.project_name">
            </div>
            <div class="form-group">
                <label>Components:</label>
                <div class="component-grid">
                    <div class="component-category" v-for="(names, category) in categories" :key="category">
                        <h4>{{ category }}</h4>
                        <div class="component-list">
                            <label v-for="name in names" :key="name" class="component-item">
                                <input type="checkbox" :value="name" v-model="form.components">
                                {{ name }}
                            </label>
                        </div>
                    </div>
                </div>
            </div>
            <details class="ports">
                <summary>Ports (optional)</summary>
                <div class="hint">Empty = first free port from the default. Between 1024 and 65535.</div>
                <div class="ports-grid">
                    <div v-for="role in portRoles" :key="role">
                        <label :for="'port-' + role">{{ role }}</label>
                        <input type="number" :id="'port-' + role" min="1024" max="65535" v-model="form.ports[role]" :placeholder="defaults[role]">
                    </div>
                </div>
            </details>
            <div class="form-group">
                <label>Docker Compose Preview:</label>
                <pre class="tree-preview">{{ dockerComposePreview }}</pre>
            </div>
            <publish-options :form="form"></publish-options>
            <button @click="createDocker" :disabled="busy || !form.project_name || !form.components.length"><i class="fas fa-plus-circle"></i> Create Project</button>
            <result-box :result="result"></result-box>
        </div>
    `,
    data() {
        return {
            form: { project_name: '', components: [], ports: { backend: '', frontend: '', database: '', redis: '' },
                    base_path: '', overwrite: false, git: false, github: false, public: false, org: '' },
            portRoles: ['backend', 'frontend', 'database', 'redis'],
            defaults: { backend: 8000, frontend: 3000, database: 5432, redis: 6379 },
            dockerComposePreview: '',
            busy: false,
            result: null,
            timer: null
        };
    },
    computed: {
        categories() { return MkdfStore.options ? MkdfStore.options.docker_components : {}; },
        previewKey() { return JSON.stringify([this.form.components, this.form.ports, this.form.project_name]); }
    },
    watch: {
        previewKey() {
            clearTimeout(this.timer);
            this.timer = setTimeout(this.previewDockerCompose, 300);
        },
        '$root.ready'() { this.fillDefaults(); }
    },
    mounted() { this.fillDefaults(); },
    methods: {
        fillDefaults() {
            if (MkdfStore.options && !this.form.base_path) this.form.base_path = MkdfStore.options.default_base_path;
        },
        async previewDockerCompose() {
            if (!this.form.components.length) { this.dockerComposePreview = ''; return; }
            try {
                const data = await postJson('/preview_docker_compose', {
                    components: this.form.components, ports: this.form.ports, project_name: this.form.project_name
                });
                this.dockerComposePreview = data.success ? data.compose_yml : `Error: ${data.error}`;
            } catch (error) {
                this.dockerComposePreview = `Error fetching Docker Compose preview: ${error}`;
            }
        },
        async createDocker() {
            this.busy = true;
            try {
                this.result = await postJson('/create_docker', this.form);
                if (this.result.success) MkdfStore.historyTick++;
            } catch (error) {
                this.result = { success: false, message: `Error creating project: ${error}` };
            }
            this.busy = false;
        }
    }
};
