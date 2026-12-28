from mkdf.templates.docker.base.service_template import DockerService
from typing import List, Dict, Any, Optional
from mkdf.templates.docker.base.db_utils import detect_database_service

class GoFiberService(DockerService):
    def get_service_config(self, components: Optional[List[str]] = None) -> Dict[str, Any]:
        if components is None:
            components = []

        db_config = detect_database_service(components)
        depends_on = []
        if db_config:
            depends_on.append(db_config['service_name'])

        config = {
            'build': {
                'context': './backend',
                'dockerfile': 'Dockerfile'
            },
            'container_name': '${PROJECT_NAME:-fullstack}-backend',
            'ports': ['3000'],
            'volumes': ['./backend:/app'],
            'networks': ['app-network']
        }

        if depends_on:
            config['depends_on'] = depends_on

        return config

    def get_dockerfile_content(self) -> Optional[str]:
        return '''FROM golang:1.25-alpine
# let Go fetch a newer toolchain if a dependency requires it
ENV GOTOOLCHAIN=auto

WORKDIR /app

COPY . .
# resolves dependencies and writes go.sum
RUN go mod tidy && go build -o /go-fiber-app .

EXPOSE 3000

CMD ["/go-fiber-app"]
'''

    def get_files(self, components: Optional[List[str]] = None) -> Dict[str, str]:
        if components is None:
            components = []

        db_config = detect_database_service(components)

        go_mod_content = (
            'module my-gofiber-app\n\n'
            'go 1.22\n\n'
            'require github.com/gofiber/fiber/v2 v2.52.5\n'
        )
        # blank import: `go mod tidy` fetches the driver, nothing is left unused
        db_import = f'\n\t_ "{db_config["req"]["gofiber"]}"' if db_config else ''
        main_go_content = f'''package main

import (
\t"fmt"
\t"os"

\t"github.com/gofiber/fiber/v2"
\t"github.com/gofiber/fiber/v2/middleware/cors"{db_import}
)

func main() {{
\tapp := fiber.New()

\t// comma-separated list injected by docker-compose; empty = default (any origin)
\tapp.Use(cors.New(cors.Config{{AllowOrigins: os.Getenv("CORS_ORIGINS")}}))

\tapp.Get("/api/health", func(c *fiber.Ctx) error {{
\t\treturn c.JSON(fiber.Map{{"status": "ok"}})
\t}})

\tif os.Getenv("DATABASE_URL") == "" {{
\t\tfmt.Println("DATABASE_URL is not set")
\t}}

\tapp.Get("/", func(c *fiber.Ctx) error {{
\t\treturn c.SendString("Hello, from Go Fiber!")
\t}})

\tapp.Listen(":3000")
}}
'''

        return {
            'go.mod': go_mod_content,
            'main.go': main_go_content
        }