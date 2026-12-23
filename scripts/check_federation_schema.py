#!/usr/bin/env python3
"""Check the newsletter HU/EN/DE schema without changing the editorial payload."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
bmi = "https://www.magyariskola.at/#organization"
fed = "https://www.kozpontiszovetseg.at/#organization"
for path, lang in (("index.html", "hu"), ("en/index.html", "en"), ("de/index.html", "de")):
    data = (root / path).read_text(encoding="utf-8")
    blocks = re.findall(r'<script type="application/ld\+json">([\s\S]*?)</script>', data)
    assert len(blocks) == 1, f"{path}: expected one structured-data script"
    obj = json.loads(blocks[0])
    assert obj["@type"] == "WebPage" and obj["inLanguage"] == lang
    assert obj["publisher"]["@id"] == bmi
    assert obj["publisher"]["parentOrganization"]["@id"] == fed
    assert obj["isPartOf"]["publisher"]["@id"] == bmi
    assert obj["about"]["@id"] == bmi
    # This edition discusses only the two holiday programme recommendations. Preserve the school/federation
    # relationship without requiring older, unrelated magazine metadata.
    assert "mentions" not in obj, f"{path}: unrelated magazine entity must stay out of this edition"
print("PASS: HU/EN/DE newsletter school, publisher and federation entity IDs.")
