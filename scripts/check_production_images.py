#!/usr/bin/env python3
"""Smoke-test published newsletter routes, crawl files, and entity schema."""
import hashlib
import json
from pathlib import Path
import re
import time
import xml.etree.ElementTree as ET
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class DeploymentPending(Exception):
    """Pages content has not reached the public edge yet."""


BASE = "https://hirlevel.magyariskola.at"
PAGES = {
    "/": ("hu", "https://hirlevel.magyariskola.at/"),
    "/de/": ("de", "https://hirlevel.magyariskola.at/de/"),
    "/en/": ("en", "https://hirlevel.magyariskola.at/en/"),
}
ALTERNATES = {
    "hu": "https://hirlevel.magyariskola.at/",
    "de": "https://hirlevel.magyariskola.at/de/",
    "en": "https://hirlevel.magyariskola.at/en/",
    "x-default": "https://hirlevel.magyariskola.at/",
}
SCHOOL = "https://www.wikidata.org/wiki/Q141274560"
MAGAZINE = "https://www.wikidata.org/wiki/Q142154314"
FOUNDER = "https://www.wikidata.org/wiki/Q56391118"
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ROOT = Path(__file__).resolve().parents[1]
EDITION_OPEN = "<!-- Winter 2026/27 event recommendations -->"
EDITION_CLOSE = "<!-- /Winter 2026/27 event recommendations -->"
EXPORTS = [
    "/exports/bmi-hirlevel-wix-2026-10-18.html",
    "/exports/bmi-hirlevel-wix-de-2026-10-18.html",
    "/exports/bmi-hirlevel-wix-en-2026-10-18.html",
]


def check_expected_bytes(route, raw, expected):
    if raw != expected:
        raise DeploymentPending(f"{route}: published bytes do not match this revision")
    return hashlib.sha256(raw).hexdigest()


def check_edition(route, raw, source):
    def event_section(value):
        if EDITION_OPEN.encode() not in value or EDITION_CLOSE.encode() not in value:
            raise DeploymentPending(f"{route}: current event list has not propagated")
        return value.split(EDITION_OPEN.encode(), 1)[1].split(EDITION_CLOSE.encode(), 1)[0]
    source_bytes = source.read_bytes()
    recap_start = b'<h2 id="orf-rathaus-title"'
    recap_end = b"</p>"

    def press_recap(value):
        if recap_start not in value:
            raise DeploymentPending(f"{route}: ORF recap has not propagated")
        return value.split(recap_start, 1)[1].split(recap_end, 2)[:2]

    if recap_start in source_bytes:
        check_expected_bytes(route + " ORF recap", b"</p>".join(press_recap(raw)),
                             b"</p>".join(press_recap(source_bytes)))
    return check_expected_bytes(route, event_section(raw), event_section(source_bytes))


def request_resource(route):
    request = Request(BASE + route, headers={"User-Agent": "BMI-Newsletter-Production-QA/1.0", "Cache-Control": "no-cache"})
    try:
        with urlopen(request, timeout=20) as response:
            if response.status != 200:
                raise ValueError(f"{route}: expected HTTP 200, got {response.status}")
            return response.geturl(), response.headers.get("Content-Type", "").lower(), response.read()
    except HTTPError as error:
        if error.code == 404 and route in {"/robots.txt", "/sitemap.xml"}:
            raise DeploymentPending(f"{route}: new crawl file is not deployed yet") from error
        raise


def audit():
    results = []
    for route, (language, canonical) in PAGES.items():
        final_url, content_type, raw = request_resource(route)
        html = raw.decode("utf-8")
        if final_url != canonical:
            raise ValueError(f"{route}: resolved to unexpected URL {final_url}")
        if "text/html" not in content_type:
            raise ValueError(f"{route}: response is not HTML")
        if f'<link rel="canonical" href="{canonical}">' not in html:
            raise DeploymentPending(f"{route}: canonical link is not at the public edge yet")
        for locale, url in ALTERNATES.items():
            if f'<link rel="alternate" hreflang="{locale}" href="{url}">' not in html:
                raise DeploymentPending(f"{route}: hreflang {locale} is not at the public edge yet")
        scripts = re.findall(r'<script type="application/ld[+]json">(.*?)</script>', html, re.S)
        if len(scripts) != 1:
            raise DeploymentPending(f"{route}: expected one JSON-LD block, found {len(scripts)}")
        schema = json.loads(scripts[0])
        if schema.get("@type") != "WebPage" or schema.get("inLanguage") != language:
            raise DeploymentPending(f"{route}: WebPage type or language is not current")
        if schema.get("publisher", {}).get("sameAs") != SCHOOL:
            raise DeploymentPending(f"{route}: Bécsi Magyar Iskola publisher identity is missing")
        periodical = schema.get("mentions", {})
        if periodical.get("@type") != "Periodical" or periodical.get("sameAs") != MAGAZINE:
            raise DeploymentPending(f"{route}: Bécsi Szelet Periodical identity is missing")
        founders = periodical.get("founder", [])
        if not isinstance(founders, list) or not any(
            row.get("@type") == "Person" and row.get("@id") == FOUNDER
            and row.get("name") == "Bánhalmi Norbert" for row in founders
        ) or not any(
            row.get("@type") == "Person" and row.get("name") == "Kovács Attila" for row in founders
        ):
            raise DeploymentPending(f"{route}: documented magazine founders are missing")
        events_sha = check_edition(route, raw, ROOT / route.strip("/") / "index.html")
        results.append({"route": route, "resolvedUrl": final_url, "htmlBytes": len(raw), "eventSha256": events_sha})

    exports = []
    for route in EXPORTS:
        _, content_type, raw = request_resource(route)
        if "text/html" not in content_type or b"<script" in raw.lower():
            raise ValueError(f"{route}: expected a script-free HTML email export")
        exports.append({"route": route, "eventSha256": check_edition(route, raw, ROOT / route.lstrip("/"))})
    runtime_route = "/assets/site.js?v=20261203"
    _, _, runtime = request_resource(runtime_route)
    runtime_sha = check_expected_bytes(runtime_route, runtime, (ROOT / "assets/site.js").read_bytes())

    robots_url, robots_type, robots_raw = request_resource("/robots.txt")
    robots = robots_raw.decode("utf-8")
    if robots_url != BASE + "/robots.txt" or "text/plain" not in robots_type:
        raise ValueError("robots.txt did not resolve as the expected text file")
    if "User-agent: *" not in robots or "Allow: /" not in robots:
        raise DeploymentPending("robots.txt crawl directives are not current")
    if f"Sitemap: {BASE}/sitemap.xml" not in robots.splitlines():
        raise DeploymentPending("robots.txt sitemap declaration is not current")

    sitemap_url, sitemap_type, sitemap_raw = request_resource("/sitemap.xml")
    if sitemap_url != BASE + "/sitemap.xml" or "xml" not in sitemap_type:
        raise ValueError("sitemap.xml did not resolve as XML")
    sitemap = ET.fromstring(sitemap_raw)
    listed_urls = {node.text for node in sitemap.findall(f".//{SITEMAP_NS}loc") if node.text}
    expected_urls = {canonical for _, canonical in PAGES.values()}
    if listed_urls != expected_urls:
        raise DeploymentPending("sitemap.xml does not yet list all three canonical newsletter URLs")

    print(json.dumps({
        "status": "PRODUCTION-VERIFIED",
        "site": BASE,
        "pages": results,
        "exports": exports,
        "runtimeSha256": runtime_sha,
        "robots": robots_url,
        "sitemap": sitemap_url,
    }), flush=True)


last_error = None
for attempt in range(12):
    try:
        audit()
        break
    except DeploymentPending as error:
        last_error = error
        print(f"Attempt {attempt + 1}/12: Pages content is still propagating: {error}", flush=True)
    except HTTPError as error:
        if error.code not in {500, 502, 503, 504}:
            raise SystemExit(f"Definitive HTTP failure: {error}") from error
        last_error = error
        print(f"Attempt {attempt + 1}/12: transient HTTP {error.code}", flush=True)
    except (URLError, TimeoutError, ConnectionError) as error:
        last_error = error
        print(f"Attempt {attempt + 1}/12: transient network error: {error}", flush=True)
    if attempt == 11:
        raise SystemExit(f"Production verification did not converge after Pages deployment: {last_error}")
    time.sleep(5)
