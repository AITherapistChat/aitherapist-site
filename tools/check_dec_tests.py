"""Check December self-check data, generated pages and public catalogs."""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from tests_dec2026_data import TESTS
from tests_next_data import TESTS as NEXT_TESTS

ROOT = Path(__file__).resolve().parent.parent
feed = json.loads((ROOT / "testy/tests.json").read_text(encoding="utf-8"))["tests"]
hub = (ROOT / "testy/index.html").read_text(encoding="utf-8")
sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
ET.fromstring(sitemap)
for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', hub, re.S):
    json.loads(block)

for test in TESTS + NEXT_TESTS:
    slug = test["slug"]
    html = (ROOT / "testy" / slug).read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" id="quiz-data">(.*?)</script>', html, re.S)
    assert match, f"No quiz data: {slug}"
    data = json.loads(match.group(1))
    assert len(data["questions"]) == len(set(data["questions"])) == 12, slug
    assert len(data["options"]) == 5, slug
    subs = data["subscales"]
    assert len(subs) == 4, slug
    assert subs[0]["items"] == list(range(12)), slug
    assert [len(s["items"]) for s in subs[1:]] == [4, 4, 4], slug
    assert sorted(i for sub in subs[1:] for i in sub["items"]) == list(range(12)), slug
    for sub in subs:
        assert sub["max"] == len(sub["items"]) * 4, (slug, sub["name"])
        assert sub["levels"][-1]["max"] == sub["max"], (slug, sub["name"])
        assert all(a["max"] < b["max"] for a, b in zip(sub["levels"], sub["levels"][1:])), slug
        for score in range(sub["max"] + 1):
            assert any(score <= level["max"] for level in sub["levels"]), (slug, score)
    assert Image.open(ROOT / "assets/testy" / f'{test["cover"]}-cover.webp').size == (1200, 630), slug
    assert Image.open(ROOT / "assets/testy" / f'{test["cover"]}-thumb.webp').size == (240, 240), slug
    assert slug in hub and slug in sitemap, slug
    assert any(item["url"].endswith(slug) and item["questions"] == 12 for item in feed), slug
    assert html.count('class="cta-box"') == 1, slug
    if test in NEXT_TESTS:
        assert re.search(r'<h1>Тест на ', html), slug
        assert re.findall(r'<h2>(.*?)</h2>', test["body"])[-1] == "Ограничения", slug
        assert "37 бесплатных психологических тестов" in hub
        assert "Тест на деперсонализацию и дереализацию" in hub
    print(f"OK {slug}")
