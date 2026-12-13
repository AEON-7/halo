#!/usr/bin/env python3
"""run_score.py --raw RAW --tag TAG --rdir OUT/results: runs the FROZEN src/score.py unchanged. The only thing it sets is the browser path:
CHROME_PATH if given, else /usr/bin/google-chrome if present, else the Chromium that Playwright ships."""
import os, sys, runpy
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "src"), os.path.join(H, "src", "vendor")]
import html_verify
c = os.environ.get("CHROME_PATH") or ("/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None)
if not c:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p: c = p.chromium.executable_path
html_verify.CHROME = c
sys.argv = [os.path.join(H, "src", "score.py")] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
