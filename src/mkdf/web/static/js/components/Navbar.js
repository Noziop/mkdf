const Navbar = {
    components: {
        'theme-selector': ThemeSelector
    },
    computed: {
        version() {
            return MkdfStore.options ? MkdfStore.options.version : '';
        }
    },
    template: `
        <header class="navbar">
            <div class="brand">
                <h1><i class="fas fa-folder-plus"></i> MKDF</h1>
                <span class="version" v-if="version">v{{ version }}</span>
            </div>
            <div class="controls">
                <theme-selector></theme-selector>
            </div>
        </header>
    `
};
