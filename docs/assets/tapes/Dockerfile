FROM ghcr.io/charmbracelet/vhs:latest
RUN apt-get update -qq && apt-get install -y -qq python3 python3-venv tree git >/dev/null && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml poetry.lock README.md /src/
COPY src /src/src
RUN python3 -m venv /opt/mkdf && /opt/mkdf/bin/pip install -q /src && ln -s /opt/mkdf/bin/mkdf /usr/local/bin/mkdf
RUN useradd -m demo
