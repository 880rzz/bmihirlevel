#!/usr/bin/env python3
"""Check the active holiday newsletter edition across web and Wix."""
from html import unescape
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("hu", "de", "en")
BASE = "https://hirlevel.magyariskola.at/"
EDITION = "2026-12-23-mamut"
WEB = {"hu": "index.html", "de": "de/index.html", "en": "en/index.html"}
EXPORT = {lang: f"exports/bmi-hirlevel-wix-{'%s-' % lang if lang != 'hu' else ''}{EDITION}.html" for lang in LANGS}
LOCALE_URL = {lang: BASE + (f"{lang}/" if lang != "hu" else "") for lang in LANGS}
GREETINGS = {
  "hu": [
    "Ajándékozz élményt karácsonyra gyermekednek és önmagadnak!",
    "Kellemes ünnepeket kívánunk! Ha még nincs meg minden a fa alatt, van egy nagyon jó tippünk."
  ],
  "de": [
    "Schenkt zu Weihnachten ein Erlebnis – eurem Kind und euch selbst!",
    "Wir wünschen euch frohe Feiertage! Falls unter dem Christbaum noch etwas fehlt, haben wir einen schönen Geschenktipp für euch."
  ],
  "en": [
    "Give your child and yourself an experience this Christmas!",
    "Happy holidays from all of us! If you’re still looking for something to put under the tree, we have a lovely gift idea for you."
  ]
}
TICKETS = "https://www.magyariskola.at/event-details/lola-alomkepei-becsi-magyar-musical-tarsulat-mamut"
ARTICLE = "https://www.becsinaplo.at/post/ahol-a-magyar-szo-dallamma-es-szinhazza-valik-a-becsi-magyar-musical-tarsulat-tortenete"
TALTOS = "https://www.magyariskola.at/event-details/taltos-dob-es-oromzene-januar-10"
TALTOS_POSTER = "https://static.wixstatic.com/media/b0aee1_c1d43997a27a42f79e7a3f876bc3e38b~mv2.png"
POSTER = "https://static.wixstatic.com/media/cd3738_62e969d759cf4a52857771d3992a3e10~mv2.png"
SCHOOL = "https://www.wikidata.org/wiki/Q141274560"
CSS = "/assets/site.css?v=20261230-support"
DONATE = "https://www.magyariskola.at/donate"
SUPPORT = {"hu": "Támogassa az iskolát", "de": "Schule unterstützen", "en": "Support the school"}
JUBILEE = {"hu": "40 éves a Bécsi Magyar Iskola · 1987–2027", "de": "40 Jahre Ungarische Schule in Wien · 1987–2027", "en": "40 years of the Hungarian School in Vienna · 1987–2027"}


def check_html(html, lang, is_export):
    assert len(html.encode("utf-8")) < 102400, "HTML must remain below Gmail's clipping threshold"
    assert f'<html lang="{lang}">' in html
    assert f'<meta name="newsletter-edition" content="{EDITION}">' in html
    assert '<meta name="newsletter-date" content="2026-12-23">' in html
    assert f'<link rel="canonical" href="{LOCALE_URL[lang]}">' in html
    for target, url in {**LOCALE_URL, "x-default": BASE}.items():
        assert f'hreflang="{target}" href="{url}"' in html
    assert html.count('class="bmi-jubilee"') == 1 and JUBILEE[lang] in html
    assert html.index(JUBILEE[lang]) < html.index("<h1")
    assert "bmi-jubilee-logo.png" in html
    h1 = re.findall(r"<h1\b[^>]*>(.*?)</h1>", html, re.S)
    assert h1 == [GREETINGS[lang][0]]
    deck = re.search(r'<p class="holiday-deck"[^>]*>(.*?)</p>', html, re.S)
    assert deck and unescape(re.sub(r"<[^>]+>", "", deck[1])) == GREETINGS[lang][1]
    assert "<strong>" in deck[1] and "<strong>Lola Álomképei</strong>" in html
    assert html.count('href="' + TICKETS + '"') == 1
    assert re.findall(r'/event-details/[^"\s<]+', html) == [TICKETS.split(".at")[1], TALTOS.split(".at")[1]]
    assert html.count('src="' + POSTER + '"') == 1

    assert html.count('id="taltos-title"') == 1
    assert html.count('href="' + TALTOS + '"') == 1
    assert 'datetime="2027-01-10T10:00:00+01:00"' in html
    assert "10:00–12:30" in html and "Schwedenplatz 2 · 1010 Wien" in html
    assert len(re.findall(r'<strong>[^<]{2,100}</strong>', html)) >= 8
    assert 'datetime="2027-01-24T14:30:00+01:00"' in html
    assert 'Freie Bühne Wien</strong> · Wiedner Hauptstraße 60B, 1040 Wien' in html
    assert html.count('id="mamut-press-title"') == 1
    assert html.index(TICKETS) < html.index(TALTOS) < html.index('id="mamut-press-title"')
    assert f'cite="{ARTICLE}" lang="hu"' in html
    assert html.count(f'hreflang="hu" href="{ARTICLE}"') == 1
    assert 'becsi-szelet-title' not in html and 'https://www.becsiszelet.at/' not in html
    if is_export:
        assert DONATE not in html and "bmi-support-menu" not in html
        assert not re.search(r"<(script|iframe|svg|video)\b", html, re.I)
        assert html.count('src="' + TALTOS_POSTER + '"') == 1
        assert html.count('href="' + LOCALE_URL[lang] + '#taltos-video"') == 2
        assert not re.search(r"\b(?:src|href)=(?:[\"'])(?!https://|mailto:)", html)
        assert html.count('data-newsletter-utility="top"') == 1
        assert html.count('data-unsubscribe-request="email"') == 1
        assert html.count('data-newsletter-browser="true"') == 1
        assert f'data-newsletter-browser="true" href="{LOCALE_URL[lang]}"' in html
        assert all(f'data-newsletter-locale="{target}"' in html for target in LANGS)
        assert 'role="presentation"' in html and '<!--[if mso]>' in html
        assert html.count("line-height:23px;border:1px solid #522531;border-radius:5px") == 2
    else:
        assert 'class="holiday-issue"' in html and CSS.lstrip("/") in html
        assert html.count(DONATE) == 1 and html.count('<details class="bmi-support-menu">') == 1
        assert f"<summary>{SUPPORT[lang]}</summary>" in html
        assert re.search(r'<div class="bmi-support-panel">[\s\S]*?<a href="' + re.escape(DONATE) + r'">', html)
        assert '<details class="bmi-support-menu" open' not in html
        assert all(html.count(f'class="{name}"') == 1 for name in (
            "holiday-feature-layout", "holiday-ticket-panel", "holiday-story",
            "holiday-event-layout", "holiday-press",
        ))
        assert html.index(TICKETS) < html.index('id="invitation-title"')
        assert html.count('id="taltos-video"') == 1
        assert f'poster="{TALTOS_POSTER}"' in html
        assert re.search(r'<video id="taltos-video" controls playsinline preload="none"', html)
        assert re.search(r'<source src="(?:[.][.]/)?taltosdob-safari[.]mp4" type="video/mp4">', html)
        assert not re.search(r'<video[^>]*\bautoplay', html)
        assert html.index('id="mamut-press-title"') < html.index("</main>") < html.index("<footer")
        scripts = re.findall(r'<script type="application/ld[+]json">(.*?)</script>', html, re.S)
        assert len(scripts) == 1
        schema = json.loads(scripts[0])
        assert schema["@type"] == "WebPage" and schema["inLanguage"] == lang
        assert schema["publisher"]["sameAs"] == SCHOOL
        assert schema["url"] == LOCALE_URL[lang]
        assert schema["publisher"]["foundingDate"] == "1987"
        assert "1987–2027" in schema["publisher"]["description"] and "1987–2027" in schema["description"]
        assert schema["publisher"]["logo"]["url"] == BASE + "assets/brand/bmi-jubilee-logo.png"


def main():
    for paths in (WEB, EXPORT):
        for lang, path in paths.items():
            try:
                check_html((ROOT / path).read_text(encoding="utf-8"), lang, paths == EXPORT)
            except AssertionError as error:
                raise AssertionError(f"{path}: {error}") from error
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    assert "User-agent: *" in robots and "Allow: /" in robots
    assert f"Sitemap: {BASE}sitemap.xml" in robots
    sitemap = ET.parse(ROOT / "sitemap.xml").getroot()
    namespace = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    urls = [node.text for node in sitemap.findall(f".//{namespace}loc")]
    assert len(urls) == 3 and set(urls) == set(LOCALE_URL.values())
    route = (ROOT / "koncert-utvonal/index.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex,follow"' in route and JUBILEE["hu"] in route
    assert "1987–2027" in (ROOT / "llms.txt").read_text(encoding="utf-8")
    assert (ROOT / "assets/brand/bmi-jubilee-logo.png").stat().st_size < 100000
    print("PASS: active BMI newsletter source contract, three web pages and three Wix exports (6/6).")


if __name__ == "__main__":
    main()
