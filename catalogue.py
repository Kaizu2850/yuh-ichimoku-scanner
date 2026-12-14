import urllib.request
import re
import json
import html
from pathlib import Path

BASE = "https://www.yuh.com/fr/app/invest/"

PAGES = {
    "actions": "stocks/",
    "etf_obligations": "etfs/",
    "crypto": "crypto/",
    "themes": "themes/"
}

catalogue = {}

for category, page in PAGES.items():
    try:
        req = urllib.request.Request(
            BASE + page,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(req, timeout=30) as r:
            source = html.unescape(
                r.read().decode("utf-8", errors="replace")
            )

        source = source.replace('\\"', '"')

        symbols = re.findall(
            r'"(?:symbol|proName)"\s*:\s*"([^"]+)"',
            source
        )

        symbols = sorted(set(
            s for s in symbols if ":" in s
        ))

        catalogue[category] = symbols

        print(category, len(symbols), "symboles")

    except Exception as e:
        catalogue[category] = []
        print(category, "ERREUR", str(e))

Path("reports").mkdir(exist_ok=True)

Path("reports/catalogue.json").write_text(
    json.dumps(catalogue, indent=2),
    encoding="utf-8"
)

print("TOTAL :", sum(map(len, catalogue.values())))
