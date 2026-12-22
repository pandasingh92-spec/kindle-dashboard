#!/usr/bin/env python3
"""Turns site/**/png.html into grayscale PNG images for Kindle screens.

The layout is sideways (wider than tall). For each size it saves:
- dashboard-<w>x<h>.png: the sideways picture, to look at;
- dashboard-<w>x<h>-kindle.png: the same picture turned a quarter turn, because a
  jailbroken Kindle draws pictures in its upright shape. Turn the Kindle sideways
  and the picture reads the right way up.
"""
import glob
import json
import os

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
pages = glob.glob(os.path.join(ROOT, "site", "**", "png.html"), recursive=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    for page_path in pages:
        folder = os.path.dirname(page_path)
        for w, h in cfg["png_sizes"]:
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto("file://" + page_path)
            page.wait_for_timeout(1500)  # let the news photo load
            tmp = os.path.join(folder, "tmp.png")
            page.screenshot(path=tmp)
            page.close()
            img = Image.open(tmp).convert("L")
            img.save(os.path.join(folder, "dashboard-%dx%d.png" % (w, h)), optimize=True)
            img.rotate(90, expand=True).save(
                os.path.join(folder, "dashboard-%dx%d-kindle.png" % (w, h)), optimize=True)
            os.remove(tmp)
    browser.close()
print("Rendered", len(pages), "page(s)")
