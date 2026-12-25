"""Smoke-test the generated explorer over HTTP, as on Pages."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from copy import deepcopy
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright, expect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--screenshots", type=Path, required=True)
    args = parser.parse_args()
    args.screenshots.mkdir(parents=True, exist_ok=True)
    data = json.loads((args.site / "mappings/catalog.json").read_text())
    report = json.loads((args.site / "progress.json").read_text())
    assert data["manifest"]["source_commit"] == report["commit"]
    server = ThreadingHTTPServer(("127.0.0.1", 0),
                                 partial(SimpleHTTPRequestHandler, directory=str(args.site)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            for width in (320, 375, 768, 1440):
                for mode in ("light", "dark"):
                    page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=mode)
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(base)
                    contextual = page.locator('.ontology-cell a[href*="corpus=bhsa"][href*="ontology=OLiA"]').first
                    expect(contextual).to_be_visible()
                    contextual.click()
                    expect(page.locator("#active")).to_contain_text("Corpus: bhsa")
                    expect(page.locator("#active")).to_contain_text("Ontology: OLiA")
                    page.get_by_role("button", name="Clear all").click()
                    expect(page.locator("#status")).to_contain_text(
                        f'{data["manifest"]["counts"]["selectors"]} native selectors')
                    page.locator("#size").select_option("50")
                    expect(page.locator("#list article")).to_have_count(50)
                    page.locator("#sort").select_option("native")
                    assert "sort=native" in page.url and "size=50" in page.url
                    page.reload()
                    expect(page.locator("#sort")).to_have_value("native")
                    expect(page.locator("#size")).to_have_value("50")
                    page.locator("#query").fill("word.sp = nmpr")
                    page.get_by_role("button", name="Search", exact=True).click()
                    page.locator("#exact").check()
                    expect(page.locator("#list")).to_contain_text("word.sp = nmpr")
                    # Use exact real selector ID to avoid assuming no other corpus uses the tag.
                    selector = next(s for s in data["selectors"] if s["corpus"] == "bhsa"
                                    and s["node"] == "word" and s["feature"] == "sp"
                                    and s["value"] == "nmpr" and s["corpus_version"] == "2021")
                    page.goto(base + "/mappings/?" + urlencode(
                        {"q": "word.sp = nmpr", "exact": 1, "corpus": "bhsa", "version": "2021"}))
                    link = page.locator("#" + selector["id"])
                    expect(link).to_be_visible()
                    expect(page.locator("#status")).to_contain_text("1 native selector ·")
                    expect(page.locator(".skip")).to_have_attribute("href", "#results")
                    link.click()
                    expect(page.locator("#detail")).to_be_visible()
                    expect(page.locator("#detail")).to_contain_text("ProperNoun")
                    expect(page.locator("#detail")).to_contain_text("Source XML")
                    # Edge endpoints do not apply to a node value.
                    expect(page.locator("#detail dt")).to_have_text(
                        ["Corpus", "Version", "Kind", "Node", "Feature", "Value"])
                    expect(page.locator(".skip")).to_have_attribute("href", "#detail")
                    page.reload()
                    expect(page.locator("#detail")).to_be_visible()
                    assert not page.locator("#search-form").is_visible()
                    page.screenshot(path=args.screenshots / f"explorer-detail-{width}-{mode}.png")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.get_by_role("button", name="Back to results").click()
                    expect(link).to_be_visible()
                    expect(link).to_be_focused()
                    page.screenshot(path=args.screenshots / f"explorer-results-{width}-{mode}.png")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.goto(base + "/mappings/?q=__no_such_mapping__")
                    expect(page.locator("#list")).to_contain_text("No matching declarations")
                    assert not errors, errors
                    page.close()
            # Adversarial review: treat source notes, identifiers and URLs as data.
            page = browser.new_page()
            malicious = deepcopy(data)
            assertion = next(a for a in malicious["assertions"] if a["target"] is not None)
            assertion["note"] = '<img src=x onerror="window.injected=true">'
            assertion["evidence"] = "javascript:window.injected=true"
            page.route("**/catalog.json", lambda route: route.fulfill(json=malicious))
            page.goto(base + "/mappings/?" + urlencode({"detail": assertion["selector_id"]}))
            expect(page.locator("#detail")).to_contain_text(assertion["note"])
            expect(page.locator("#detail")).to_contain_text(assertion["evidence"])
            assert page.locator("#detail img").count() == 0
            assert page.locator('#detail a[href^="javascript:"]').count() == 0
            assert page.evaluate("window.injected === undefined")
            page.unroute("**/catalog.json")
            page.route("**/catalog.json", lambda route: route.fulfill(status=503, body="Unavailable"))
            page.goto(base + "/mappings/")
            expect(page.locator("#status")).to_contain_text("Unable to load the mapping catalog")
            page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
