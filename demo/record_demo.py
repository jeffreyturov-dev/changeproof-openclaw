#!/usr/bin/env python3
"""Record the real generated artifacts as a concise WebM demo (Playwright)."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "video"
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    launch_options = {"headless": True, "args": ["--no-sandbox"]}
    if os.environ.get("CHROMIUM_PATH"):
        launch_options["executable_path"] = os.environ["CHROMIUM_PATH"]
    browser = p.chromium.launch(**launch_options)
    context = browser.new_context(viewport={"width": 1280, "height": 720}, record_video_dir=str(OUT),
                                  record_video_size={"width": 1280, "height": 720})
    page = context.new_page()
    page.goto("http://127.0.0.1:8794/demo/index.html", wait_until="networkidle")
    page.wait_for_timeout(3500)
    page.click('button[data-view="evidence"]')
    page.wait_for_timeout(5000)
    page.click('button[data-view="state"]')
    page.wait_for_timeout(4500)
    page.click('button[data-view="report"]')
    page.wait_for_timeout(3500)
    page.locator('#report-text').evaluate('(el) => el.scrollTop = 180')
    page.wait_for_timeout(3000)
    page.click('button[data-view="run"]')
    page.wait_for_timeout(3000)
    video = page.video
    context.close()
    browser.close()
    source = Path(video.path())
    target = OUT / "changeproof-demo.webm"
    shutil.copyfile(source, target)
    print(target)
