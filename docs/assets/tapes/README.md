# Demo GIFs

The GIFs in `docs/assets/` are generated, not hand-made, so they can be rebuilt after an interface change. Everything runs in Docker: nothing is installed on your machine.

```bash
# from the repository root
docker build -f docs/assets/tapes/Dockerfile -t mkdf-demo .

# terminal demos (VHS): cli.tape -> cli.gif, guided.tape -> guided.gif
cd docs/assets/tapes
docker run --rm -v "$PWD:/vhs" --user "$(id -u):$(id -g)" -e HOME=/tmp -w /vhs mkdf-demo cli.tape
docker run --rm -v "$PWD:/vhs" --user "$(id -u):$(id -g)" -e HOME=/tmp -w /vhs mkdf-demo guided.tape
```

The web GIF is a Playwright video (`record_web.py`, against `mkdf web` running in a container on port 19790) converted with ffmpeg (`fps=5`, 800 px wide, 48 colours to stay around 2 MB). Move the generated `*.gif` files to `docs/assets/`.
