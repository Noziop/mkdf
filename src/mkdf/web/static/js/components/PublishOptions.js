// Where to create the project, whether to replace an existing one, and the optional GitHub step.
// `form` is the parent's reactive object; `project` is false for patterns (folder only).
const PublishOptions = {
    props: { form: { type: Object, required: true }, project: { type: Boolean, default: true }, repo: { type: Boolean, default: null } },
    computed: {
        showRepo() {
            return this.repo === null ? this.project : this.repo;
        },
        github() {
            return MkdfStore.options ? MkdfStore.options.github : { available: false, authenticated: false, install_hint: '' };
        },
        gitUsable() {
            return !!(MkdfStore.options && MkdfStore.options.git && MkdfStore.options.git.available);
        },
        githubUsable() {
            return this.github.available && this.github.authenticated;
        },
        githubReason() {
            if (!this.github.available) return `The GitHub CLI (gh) is not installed. Install it: ${this.github.install_hint}`;
            if (!this.github.authenticated) return 'You are not logged in to GitHub. Run "gh auth login" in a terminal, then reload this page.';
            return '';
        }
    },
    template: `
        <div class="options-box">
            <div class="form-group">
                <label :for="'base-' + uid">Create in folder:</label>
                <input type="text" :id="'base-' + uid" v-model="form.base_path" placeholder="/path/to/folder">
            </div>
            <template v-if="project">
                <label class="check">
                    <input type="checkbox" v-model="form.overwrite"> Replace it if it already exists
                </label>
                <div class="hint inline warn" v-if="form.overwrite">An existing folder with this name will be deleted first.</div>
            </template>
            <template v-if="showRepo">
                <div class="hint inline" v-if="!project">Git / GitHub: the pattern must be inside one new top-level folder, e.g. my-app/{src/,docs/}; the repository is created in that folder.</div>
                <label class="check" :class="{ disabled: !gitUsable || form.github }" v-if="!form.github">
                    <input type="checkbox" v-model="form.git" :disabled="!gitUsable"> Initialise a local git repository (a point to go back to)
                </label>
                <div class="hint inline" v-if="!gitUsable">git is not installed on this machine.</div>
                <label class="check" :class="{ disabled: !githubUsable }">
                    <input type="checkbox" v-model="form.github" :disabled="!githubUsable"> Create a GitHub repository
                </label>
                <div class="hint inline" v-if="!githubUsable">{{ githubReason }}</div>
                <div class="sub-option" v-if="form.github && githubUsable">
                    <label class="check"><input type="checkbox" v-model="form.public"> Public (private by default)</label>
                    <div class="form-group">
                        <label :for="'org-' + uid">Organisation (empty = your own account):</label>
                        <input type="text" :id="'org-' + uid" v-model="form.org" placeholder="my-organisation">
                    </div>
                </div>
            </template>
        </div>
    `,
    data() {
        return { uid: Math.random().toString(36).slice(2, 8) };
    }
};

// Inline outcome of the last action (replaces the old alert() popups).
const ResultBox = {
    props: { result: { type: Object, default: null } },
    template: `
        <div v-if="result" class="result" :class="result.success ? 'ok' : 'err'" role="status">
            {{ result.message }}
            <div class="sub" v-if="result.github" :class="result.github.success ? '' : 'warn'">{{ result.github.message }}</div>
        </div>
    `
};
