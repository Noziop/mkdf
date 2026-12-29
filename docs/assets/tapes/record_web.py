from playwright.sync_api import sync_playwright
S="."
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={"width":1100,"height":760},record_video_dir=S+"/vid",record_video_size={"width":1100,"height":760})
    pg=ctx.new_page()
    pg.goto("http://localhost:19790/",wait_until="networkidle"); pg.wait_for_timeout(1500)
    pg.fill("input[placeholder='/path/to/folder'] >> nth=0","/tmp/out")
    pg.type("#pattern-input","{my-app/src/{api,models}/,my-app/docs/README.md,my-app/tests/test_api.py}",delay=40)
    pg.wait_for_timeout(2000)
    pg.click("button:has-text('Create') >> nth=0"); pg.wait_for_timeout(2000)
    pg.click(".tab:has-text('Docker Combos')"); pg.wait_for_timeout(1000)
    pg.fill("input[placeholder='/path/to/folder'] >> nth=2","/tmp/out")
    pg.type("#docker-project-name","my-stack",delay=70)
    for c in ("fastapi","vue","postgresql","traefik"):
        pg.check(f"input[type=checkbox][value={c}]"); pg.wait_for_timeout(700)
    pg.wait_for_timeout(2000)
    pg.mouse.wheel(0,500); pg.wait_for_timeout(1500)
    pg.click("button:has-text('Create Project') >> nth=1"); pg.wait_for_timeout(2500)
    pg.mouse.wheel(0,900); pg.wait_for_timeout(2000)
    pg.click(".tab:has-text('History')"); pg.wait_for_timeout(2500)
    ctx.close(); b.close()
