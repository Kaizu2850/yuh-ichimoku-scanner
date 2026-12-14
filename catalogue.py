import subprocess
import sys
import json
import re
from pathlib import Path

subprocess.check_call([
    sys.executable, "-m", "pip", "install", "playwright"
])

subprocess.check_call([
    sys.executable, "-m", "playwright",
    "install", "--with-deps", "chromium"
])

from playwright.sync_api import sync_playwright

BASE = "https://www.yuh.com/fr/app/invest/"

PAGES = {
    "actions": "stocks/",
    "etf_obligations": "etfs/",
    "crypto": "crypto/",
    "themes": "themes/"
}

catalogue = {}
diagnostics = {}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)

    for category, suffix in PAGES.items():
        page = browser.new_page()
        symbols = set()
        errors = []
        frames = []
        cookies = False

        def extract(text):
            text = text.replace('\\"', '"')
            found = re.findall(
                r'"(?:symbol|proName|ticker)"\s*:\s*"([^"]+)"',
                text
            )
            symbols.update(s for s in found if ":" in s)

        def response_handler(response):
            try:
                content_type = response.headers.get(
                    "content-type", ""
                )
                if "json" in content_type:
                    extract(response.text())
            except Exception:
                pass

        page.on("response", response_handler)

        try:
            response = page.goto(
                BASE + suffix,
                wait_until="domcontentloaded",
                timeout=60000
            )

            status = response.status if response else None

            try:
                page.locator(
                    "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll"
                ).click(timeout=10000)
                cookies = True
                page.wait_for_timeout(5000)
                print("Cookies acceptes")
            except Exception as e:
                errors.append("Cookies: " + str(e))

            for _ in range(8):
                page.mouse.wheel(0, 1000)
                page.wait_for_timeout(1500)

            for frame in page.frames:
                try:
                    extract(frame.content())
                    frames.append(frame.url)
                except Exception as e:
                    errors.append(str(e))

            diagnostics[category] = {
                "status": status,
                "url": page.url,
                "cookies_accepted": cookies,
                "frames": frames,
                "errors": errors
            }

        except Exception as e:
            diagnostics[category] = {"error": str(e)}

        catalogue[category] = sorted(symbols)
        print(category, len(symbols), "symboles")
        page.close()

    browser.close()

Path("reports").mkdir(exist_ok=True)

Path("reports/catalogue.json").write_text(
    json.dumps(catalogue, indent=2),
    encoding="utf-8"
)

Path("reports/diagnostics.json").write_text(
    json.dumps(diagnostics, indent=2),
    encoding="utf-8"
)

print("TOTAL :", sum(map(len, catalogue.values())))
