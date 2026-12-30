const TemplateCreator = {
    components: { 'publish-options': PublishOptions, 'result-box': ResultBox },
    template: `
        <div class="tab-content active">
            <h2>Templates</h2>
            <div class="form-group">
                <label for="template-project-name">Project Name:</label>
                <input type="text" id="template-project-name" v-model="form.project_name">
            </div>
            <div class="form-group">
                <label for="template-type">Template Type:</label>
                <select id="template-type" v-model="form.template_type">
                    <option v-if="!groups" value="" disabled>Loading...</option>
                    <optgroup v-for="(names, group) in groups" :key="group" :label="group">
                        <option v-for="name in names" :key="name" :value="name">{{ name }}</option>
                    </optgroup>
                </select>
            </div>
            <publish-options :form="form"></publish-options>
            <button @click="createTemplate" :disabled="busy || !form.project_name || !form.template_type"><i class="fas fa-plus-circle"></i> Create Project</button>
            <result-box :result="result"></result-box>
        </div>
    `,
    data() {
        return {
            form: { project_name: '', template_type: '', base_path: '', overwrite: false, git: false, github: false, public: false, org: '' },
            busy: false,
            result: null
        };
    },
    computed: {
        groups() { return MkdfStore.options ? MkdfStore.options.templates : null; }
    },
    watch: {
        groups: { immediate: true, handler(groups) {
            if (!groups) return;
            if (!this.form.base_path) this.form.base_path = MkdfStore.options.default_base_path;
            if (!this.form.template_type) this.form.template_type = Object.values(groups)[0][0];
        } }
    },
    methods: {
        async createTemplate() {
            this.busy = true;
            try {
                this.result = await postJson('/create_template', this.form);
                if (this.result.success) MkdfStore.historyTick++;
            } catch (error) {
                this.result = { success: false, message: `Error creating project: ${error}` };
            }
            this.busy = false;
        }
    }
};
