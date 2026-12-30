#!/usr/bin/env python3
"""Confirm that the matching newsletter edition is published on all routes."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

from check_newsletter_contract import BASE, CSS, EXPORT, LOCALE_URL, ROOT, WEB, check_html


def verify(job):
    url, source, mime, lang, export = job
    request = Request(url, headers={"User-Agent": "BMI-Newsletter-Production-QA/1.0", "Cache-Control": "no-cache"})
    with urlopen(request, timeout=16) as response:
        if response.status != 200 or response.geturl() != url or mime not in response.headers.get("Content-Type", "").lower():
            raise ValueError(f"{url}: unexpected status, redirect or content type")
        raw = response.read()
    if raw != (ROOT / source).read_bytes():
        raise ValueError(f"{url}: public response differs from the checked-out source")
    if lang:
        check_html(raw.decode("utf-8"), lang, export)
    return {"url": url, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    jobs = [(LOCALE_URL[lang], source, "text/html", lang, False) for lang, source in WEB.items()]
    jobs.extend((BASE + source, source, "text/html", lang, True) for lang, source in EXPORT.items())
    jobs.extend(((BASE.rstrip("/") + CSS, "assets/site.css", "text/css", None, False),
                 (BASE + "robots.txt", "robots.txt", "text/plain", None, False),
                 (BASE + "sitemap.xml", "sitemap.xml", "xml", None, False),
                 (BASE + "koncert-utvonal/", "koncert-utvonal/index.html", "text/html", None, False),
                 (BASE + "assets/brand/bmi-jubilee-logo.png", "assets/brand/bmi-jubilee-logo.png", "image/png", None, False),
                 (BASE + "llms.txt", "llms.txt", "text/plain", None, False)))
    for attempt in range(12):
        try:
            with ThreadPoolExecutor(max_workers=9) as executor:
                results = list(executor.map(verify, jobs))
            print(json.dumps({"status": "PRODUCTION-VERIFIED", "resources": results}), flush=True)
            return
        except (ValueError, AssertionError, URLError, TimeoutError, ConnectionError) as error:
            print(f"Attempt {attempt + 1}/12: {error}", flush=True)
            if attempt == 11:
                raise SystemExit("Production verification did not converge") from error
        time.sleep(8)


if __name__ == "__main__":
    main()
