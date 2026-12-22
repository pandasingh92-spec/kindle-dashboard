#!/usr/bin/env python3
"""Turns site/**/png.html into grayscale PNG images sized for Kindle screens.

The always-on (jailbroken) Kindle downloads one of these images.
File names: dashboard-<width>x<height>.png, next to each png.html.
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
            tmp = os.path.join(folder, "tmp.png")
            page.screenshot(path=tmp)
            page.close()
            img = Image.open(tmp).convert("L")
            img.save(os.path.join(folder, "dashboard-%dx%d.png" % (w, h)), optimize=True)
            os.remove(tmp)
    browser.close()
print("Rendered", len(pages), "page(s)")
