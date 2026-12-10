#!/usr/bin/env python3
"""Regression contract for the current BMI newsletter web pages and Wix email exports."""
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "index.html": "hu",
    "de/index.html": "de",
    "en/index.html": "en",
    "exports/bmi-hirlevel-wix-2026-10-18.html": "hu",
    "exports/bmi-hirlevel-wix-de-2026-10-18.html": "de",
    "exports/bmi-hirlevel-wix-en-2026-10-18.html": "en",
}
EVENT_LINKS = [
    "https://www.magyariskola.at/event-details/narnia-nyomaban",
    "https://lilarum.at/veranstaltungsreihe/a-legcsinosabb-orias/",
    "https://www.magyariskola.at/event-details/adventi-bazar-2026",
    "https://www.magyariskola.at/event-details/lola-alomkepei-becsi-magyar-musical-tarsulat-mamut"
]
EVENT_SLOTS = [
    "2026-12-06T17:00:00+01:00",
    "2026-12-07T18:00:00+01:00",
    "2026-12-08T15:30:00+01:00",
    "2026-12-13T15:00:00+01:00",
    "2027-01-24T14:30:00+01:00"
]
REMOVED_EVENT_MARKERS = ("becsi-magyar-mikulas", "ruhacsere-party-2026-osz", "koncz-zsuzsa-becs",
                         "jazzjatszoter-becsben", "taltos-dob-es-oromzene-schwedenplatz",
                         "hangolodj-onmagadra", "kicsi-svung-bemutatja-narnia-nyomaban")
SECTION_OPEN = "<!-- Winter 2026/27 event recommendations -->"
SECTION_CLOSE = "<!-- /Winter 2026/27 event recommendations -->"
MAMUT_ARTICLE = "https://www.becsinaplo.at/post/ahol-a-magyar-szo-dallamma-es-szinhazza-valik-a-becsi-magyar-musical-tarsulat-tortenete"

for path, lang in PAGES.items():
    html = (ROOT / path).read_text(encoding="utf-8")
    prefix = f"{path}: "
    is_export = path.startswith("exports/")
    assert len(html.encode("utf-8")) < 150000, prefix + "HTML exceeds 150 KB"
    assert f'<html lang="{lang}">' in html, prefix + "incorrect locale"
    assert len(re.findall(r"<h1\b", html)) == 1, prefix + "expected one H1"
    assert ("programajánló" in html.lower()
            or "programmempfehlungen" in html.lower()
            or "events guide" in html.lower()), prefix + "program guide identity missing"
    assert "halloween" not in html.lower(), prefix + "obsolete Halloween references"
    start, end = html.find(SECTION_OPEN), html.find(SECTION_CLOSE)
    assert 0 <= start < end, prefix + "missing event section boundaries"
    section = html[start:end]
    strip_id = 'id="taltos-dob"'
    assert html.count(strip_id) == 1 and html.index(strip_id) > end, prefix + "Táltos dob belongs in a single lower strip, outside the programme list"
    assert html.count('https://www.magyariskola.at/event-details/taltos-dob-es-oromzene-januar-10') == 1 and 'https://www.magyariskola.at/event-details/taltos-dob-es-oromzene-januar-10' not in section, prefix + "incorrect or duplicate Táltos dob registration link"
    assert 'https://taltosdob.magyariskola.at/#info' in html[html.index(strip_id):], prefix + "evergreen Táltos dob link missing"
    assert '10:00–12:30' in html[html.index(strip_id):], prefix + "Táltos dob hours missing"
    if not is_export:
        assert html.index("</main>") < html.index(strip_id) < html.index('<footer class="site-foot">'), prefix + "Táltos dob is not in the bottom band"
        assert 'datetime="2027-01-10T10:00:00+01:00"' in html, prefix + "wrong Táltos dob start"
        assert 'data-taltos-session-until="2027-01-10T12:30:00+01:00"' in html, prefix + "wrong Táltos dob expiry"
    assert "orf-rathaus" not in html and "stories/3382528/" not in html, prefix + "removed ORF recap remains"
    assert html.count('id="mamut-press-title"') == 1, prefix + "maMUT highlight missing or duplicated"
    assert html.index('id="mamut-press-title"') < start, prefix + "maMUT highlight must precede the event listings"
    assert f'cite="{MAMUT_ARTICLE}" lang="hu"' in html, prefix + "original quote source missing"
    assert f'hreflang="hu" href="{MAMUT_ARTICLE}"' in html, prefix + "original article link missing"
    assert "„Saját darabokkal és saját dalokkal dolgozunk.”" in html, prefix + "published quote missing"
    titles = re.findall(r"<h3[^>]*>(.*?)</h3>", section, re.S)
    assert len(titles) == len(EVENT_LINKS), prefix + "unexpected current event card count"
    expected_title_patterns = [r"(?i)narnia", r"(?i)(óriás|riese|giant)",
                               r"(?i)(bazár|basar|bazaar)", r"(?i)lola"]
    for position, (title, pattern) in enumerate(zip(titles, expected_title_patterns), start=1):
        assert re.search(pattern, title), prefix + f"chronological event order incorrect at card {position}: {title}"
    if is_export:
        assert "margin:12px 28px" not in section, prefix + "music therapy/Narnia card outside Wix table row"
    assert "SPONTÁN" not in html and "darvasi" not in html.lower(), prefix + "removed events still present"
    assert "telapo-backstage-2025" not in html, prefix + "removed Santa recap still present"
    assert "https://shop.svung.at/show/8894" not in section, prefix + "past Puss in Boots event remains"
    assert "svung-8894" not in section, prefix + "past Puss event marker remains"
    actual_links = re.findall(r'<a\b[^>]*\bhref="([^"]+)"', section)
    assert actual_links == EVENT_LINKS, prefix + "wrong event links/order or duplicates"
    assert not any(marker in section for marker in REMOVED_EVENT_MARKERS), prefix + "outdated event link"
    assert '<meta name="newsletter-date" content="2026-12-03">' in html, prefix + "edition date mismatch"
    assert 'https://static.wixstatic.com/media/cd3738_62e969d759cf4a52857771d3992a3e10~mv2.png' in section, prefix + "official Lola event poster missing"
    if not is_export:
        assert re.findall(r'<time datetime="([^"]+)"', section) == EVENT_SLOTS, prefix + "incorrect Vienna time slots"
        assert 'assets/site.js?v=20261203' in html and 'event-calendar' in html, prefix + "expiry runtime or calendar fallback missing"
    assert "gospel" not in html.lower(), prefix + "removed Gospel listing still present"
    if path == "index.html":
        assert html.index('id="becsi-szelet-title"') < html.index('id="magyar-foglalkozasok"') < html.index("</main>"), prefix + "Hungarian-language block must be last before the footer"
    assert 'id="kozosseg"' in html, prefix + "community section missing"
    assert '#101F33' not in html.upper(), prefix + "obsolete palette"
    if is_export:
        browser_urls = {
            "hu": "https://hirlevel.magyariskola.at/",
            "de": "https://hirlevel.magyariskola.at/de/",
            "en": "https://hirlevel.magyariskola.at/en/",
        }
        localized_browser_labels = {"hu": "Megnyitás böngészőben",
                                    "de": "Im Browser öffnen",
                                    "en": "View in browser"}
        assert html.count('data-newsletter-utility="top"') == 1, prefix + "missing or duplicate top utility bar"
        assert html.count('<div data-newsletter-langs') == 1, prefix + "missing or duplicate language selector"
        assert html.count('data-newsletter-browser="true"') == 1, prefix + "browser link must appear exactly once"
        assert f'data-newsletter-browser="true" href="{browser_urls[lang]}"' in html, prefix + "incorrect browser URL"
        assert localized_browser_labels[lang] in html, prefix + "localized browser label missing"
        for locale, url in browser_urls.items():
            assert f'data-newsletter-locale="{locale}"' in html, prefix + f"missing {locale} switch"
            assert f'href="{url}"' in html, prefix + f"missing {locale} destination"
        assert len(re.findall(r'<a[^>]+aria-current="page"', html)) == 1, prefix + "expected one selected language link"
        assert (html.index('data-newsletter-utility="top"') <
                html.index('data-unsubscribe-request="email"')), prefix + "utility bar is not first"
        assert "<script" not in html.lower(), prefix + "email export contains script"
        assert 'data-unsubscribe-request="email"' in html, prefix + "email unsubscribe mechanism missing"
        community_buttons = re.findall(r'<a href="https://chat\.whatsapp\.com/[^"]+" style="([^"]+)"', html)
        assert len(community_buttons) == 2, prefix + "two community WhatsApp buttons required"
        assert all("color:#FFFFFF;" in style for style in community_buttons), prefix + "community CTA text must be white on red"
        assert '.newsletter-shell a[href^="https://chat.whatsapp.com/"]{color:#FFFFFF!important' in html, prefix + "community CTA CSS contrast override missing"
        assert html.count('assets/brand/bmi-logo.webp') >= 1, prefix + "working BMI logo asset missing"
        assert 'assets/bmi-logo-272.png' not in html, prefix + "obsolete BMI logo path"
        assert section.count('class="bmi-event-card"') == len(EVENT_LINKS), prefix + "event cards have inconsistent wrappers"
        assert section.count('background:#A61920;color:#FFFFFF;font:700 14px/1.4 system-ui') == len(EVENT_LINKS), prefix + "not all program buttons have white-on-red inline styling"
        assert section.count('aspect-ratio:auto;object-fit:contain;background:#FFFFFF') == len(EVENT_LINKS), prefix + "event images must keep intrinsic image ratios"
        assert 'margin:12px 28px' not in section, prefix + "legacy non-tabular cards remain"
        assert 'aspect-ratio:1/1' not in section, prefix + "forced square event image ratio remains"
        assert 'object-fit:cover' not in section, prefix + "cropped event image remains"
        assert 'data-event="svung-8894"' not in section, prefix + "past SVUNG export card remains"
        assert "IMG_7001.webp" not in section, prefix + "past puppet event image remains"
        assert 'rel="canonical"' in html, prefix + "canonical missing"
        assert 'hreflang="x-default"' in html, prefix + "hreflang missing"
    else:
        canonical = {
            "index.html": "https://hirlevel.magyariskola.at/",
            "de/index.html": "https://hirlevel.magyariskola.at/de/",
            "en/index.html": "https://hirlevel.magyariskola.at/en/",
        }[path]
        assert f'<link rel="canonical" href="{canonical}">' in html, prefix + "canonical URL missing"
        alternates = {
            "hu": "https://hirlevel.magyariskola.at/",
            "de": "https://hirlevel.magyariskola.at/de/",
            "en": "https://hirlevel.magyariskola.at/en/",
            "x-default": "https://hirlevel.magyariskola.at/",
        }
        for locale, url in alternates.items():
            assert f'<link rel="alternate" hreflang="{locale}" href="{url}">' in html, prefix + f"hreflang {locale} missing"
        schema_match = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        assert schema_match, prefix + "JSON-LD script missing"
        schema = json.loads(schema_match.group(1))
        assert schema.get("@type") == "WebPage", prefix + "expected WebPage schema"
        assert schema.get("inLanguage") == lang, prefix + "JSON-LD locale mismatch"
        assert schema.get("publisher", {}).get("sameAs") == "https://www.wikidata.org/wiki/Q141274560", prefix + "school publisher identity mismatch"
        periodical = schema.get("mentions", {})
        assert periodical.get("@type") == "Periodical", prefix + "magazine must remain a Periodical mention"
        assert periodical.get("sameAs") == "https://www.wikidata.org/wiki/Q142154314", prefix + "magazine Wikidata identity mismatch"
        founders = periodical.get("founder", [])
        assert isinstance(founders, list) and len(founders) == 2, prefix + "both documented founders required"
        assert any(p.get("@type") == "Person" and p.get("@id") == "https://www.wikidata.org/wiki/Q56391118"
                   and p.get("name") == "Bánhalmi Norbert" for p in founders), prefix + "Norbert founder identity mismatch"
        assert any(p.get("@type") == "Person" and p.get("name") == "Kovács Attila"
                   for p in founders), prefix + "Kovács founder identity mismatch"
        assert periodical.get("publisher", {}).get("@id") == "https://www.kozpontiszovetseg.at/#organization", prefix + "magazine publisher mismatch"
        assert all(re.sub(r"[^a-z]", "", value.lower()) in html.lower() for value in (lang,)), prefix + "language marker missing"
        assert "https://www.becsiszelet.at/" in html, prefix + "permanent magazine recommendation missing"
        assert "https://www.wikidata.org/wiki/Q142154314" in html, prefix + "magazine entity JSON-LD missing"
        assert "https://www.wikidata.org/wiki/Q141274560" in html, prefix + "school entity JSON-LD missing"
        assert "<script" in html.lower(), prefix + "web page scripts missing"
        assert 'href="mailto:' in html, prefix + "unsubscription contact missing"
        assert "csizmas-kandur.webp" not in section, prefix + "past Puss in Boots poster remains"
        assert 'class="josda"' in html, prefix + "web Ceridwen experience missing"
robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
assert "User-agent: *" in robots and "Allow: /" in robots, "robots.txt must allow public crawling"
assert "Sitemap: https://hirlevel.magyariskola.at/sitemap.xml" in robots, "robots.txt sitemap declaration missing"
sitemap = ET.parse(ROOT / "sitemap.xml").getroot()
namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
sitemap_urls = {node.text for node in sitemap.findall(f".//{namespace}loc") if node.text}
expected_sitemap_urls = {
    "https://hirlevel.magyariskola.at/",
    "https://hirlevel.magyariskola.at/de/",
    "https://hirlevel.magyariskola.at/en/",
}
assert sitemap_urls == expected_sitemap_urls, "sitemap.xml must list each canonical newsletter URL exactly once"
print("BMI newsletter identity and current web/export contracts: 6/6 passed.")
