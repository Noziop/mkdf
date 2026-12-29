from mkdf.templates.docker.base.service_template import DockerService
from typing import List, Dict, Any, Optional
from mkdf.templates.docker.base.db_utils import detect_database_service

class NuxtJSService(DockerService):
    def get_service_config(self, components: Optional[List[str]] = None) -> Dict[str, Any]:
        if components is None:
            components = []

        backend_type = next((c for c in components if c in ['fastapi', 'flask', 'django', 'express', 'gofiber', 'laravel', 'symfony']), None)
        
        environment = []
        if backend_type:
            environment.append(f'NUXT_PUBLIC_API_URL=__MKDF_API_URL__')

        return {
            'build': {
                'context': './frontend',
                'dockerfile': 'Dockerfile'
            },
            'container_name': '${PROJECT_NAME:-fullstack}-frontend',
            'ports': ['3000'],
            'environment': environment,
            'volumes': ['./frontend:/app', '/app/node_modules'],
            'networks': ['app-network']
        }

    def get_dockerfile_content(self):
        return '''FROM node:22-alpine

WORKDIR /app

COPY package*.json ./ 
RUN npm install

COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
'''

    def get_files(self, components: Optional[List[str]] = None) -> Dict[str, str]:
        if components is None:
            components = []

        backend_type = next((c for c in components if c in ['fastapi', 'flask', 'django', 'express', 'gofiber', 'laravel', 'symfony']), None)
        api_url_display = '__MKDF_API_URL__'
        if backend_type:
            api_url_display = f'__MKDF_API_URL__'

        return {
            'package.json': '''{
  "name": "nuxt-app",
  "private": true,
  "scripts": {
    "build": "nuxt build",
    "dev": "nuxt dev",
    "generate": "nuxt generate",
    "preview": "nuxt preview",
    "postinstall": "nuxt prepare"
  },
  "devDependencies": {
    "nuxt": "^3.15.0"
  }
}
''',
            'app.vue': f'''<script setup>
const config = useRuntimeConfig()
const apiBase = config.public.apiBase || '{api_url_display}'
const status = ref('checking...')

onMounted(async () => {{
  try {{
    const r = await fetch(`${{apiBase}}/health`)
    status.value = (await r.json()).status
  }} catch (e) {{
    status.value = 'unreachable: ' + e.message
  }}
}})
</script>

<template>
  <div>
    <h1>Hello from Nuxt.js!</h1>
    <p>Backend API URL: {{{{ apiBase }}}}</p>
    <p>API status: {{{{ status }}}}</p>
  </div>
</template>
''',
            'nuxt.config.ts': f'''// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({{
  devtools: {{
    enabled: true
  }},
  runtimeConfig: {{
    public: {{
      apiBase: process.env.NUXT_PUBLIC_API_URL || '{api_url_display}'
    }}
  }}
}})
'''
        }
