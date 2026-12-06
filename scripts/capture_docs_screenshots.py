#!/usr/bin/env python3
"""Captures REAL screenshots of the running ContextForge app for the visual manual (public/docs/screenshots/).

Usage (with the dev server already running, see README):
    python scripts/capture_docs_screenshots.py --base-url http://127.0.0.1:8000

Offline workspaces (no CDN access): pass --vendor <dir> with the npm packages the app loads from CDNs
(tailwindcss@3 build, alpinejs, htmx.org, marked, turndown, highlight.js, font-awesome...). Requests to those CDNs are
fulfilled from disk; the application code is not modified.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

from playwright.sync_api import Page, Route, sync_playwright

VIEWPORT = {"width": 1440, "height": 900}
MOBILE_VIEWPORT = {"width": 390, "height": 844}

# CDN URL regex -> path relative to --vendor (None = empty 200 response, e.g. the Tailwind runtime when CSS is prebuilt)
VENDOR_MAP: tuple[tuple[str, str | None], ...] = (
    (r"cdn\.tailwindcss\.com", None),
    (r"unpkg\.com/htmx\.org", "node_modules/htmx.org/dist/htmx.min.js"),
    (r"unpkg\.com/htmx-ext-sse", "node_modules/htmx-ext-sse/sse.js"),
    (r"unpkg\.com/alpinejs", "node_modules/alpinejs/dist/cdn.min.js"),
    (r"marked@12", "node_modules/marked/lib/marked.umd.js"),
    (r"turndown@7", "node_modules/turndown/lib/turndown.browser.umd.js"),
    (r"mermaid@10", "node_modules/mermaid/dist/mermaid.min.js"),
    (r"highlight\.js/11\.9\.0/styles/atom-one-dark", "node_modules/highlight.js/styles/atom-one-dark.min.css"),
    (r"highlight\.js/11\.9\.0/highlight\.min", "node_modules/@highlightjs/cdn-assets/highlight.min.js"),
    (r"mammoth/1\.6\.0", "node_modules/mammoth/mammoth.browser.min.js"),
    (r"xlsx/0\.18\.5", "node_modules/xlsx/dist/xlsx.full.min.js"),
    (r"font-awesome/6\.5\.1/css/all\.min\.css", "node_modules/@fortawesome/fontawesome-free/css/all.min.css"),
    (r"font-awesome/6\.5\.1/webfonts/(.+?)(\?|$)", "node_modules/@fortawesome/fontawesome-free/webfonts/{0}"),
)
EXTERNAL = re.compile(r"^https?://(?!127\.0\.0\.1|localhost)")
CONTENT_TYPES = {".js": "application/javascript", ".css": "text/css", ".woff2": "font/woff2", ".ttf": "font/ttf"}


def install_vendor_routes(page: Page, vendor: Path | None) -> None:
    """Serve known CDN assets from disk; abort other external requests so pages never hang offline."""

    def handler(route: Route) -> None:
        url = route.request.url
        if not EXTERNAL.match(url):
            return route.continue_()
        if vendor is not None:
            for pattern, rel in VENDOR_MAP:
                match = re.search(pattern, url)
                if not match:
                    continue
                if rel is None:
                    return route.fulfill(status=200, content_type="application/javascript", body="window.tailwind=window.tailwind||{};")
                path = vendor / rel.format(*match.groups())
                if path.is_file():
                    return route.fulfill(status=200, content_type=CONTENT_TYPES.get(path.suffix, "application/octet-stream"), body=path.read_bytes())
        return route.abort()

    page.route("**/*", handler)


def inject_prebuilt_tailwind(page: Page, vendor: Path | None) -> None:
    css = vendor / "tailwind.out.css" if vendor else None
    if css and css.is_file():
        page.add_init_script(
            "document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');"
            f"s.textContent={css.read_text(encoding='utf-8')!r};document.head.appendChild(s);}});"
        )


def settle(page: Page, extra_ms: int = 700) -> None:
    page.wait_for_load_state("networkidle", timeout=20000)
    page.wait_for_timeout(extra_ms)


def shot(page: Page, out: Path, name: str, *, full_page: bool = False) -> Path:
    target = out / f"{name}.png"
    page.screenshot(path=str(target), full_page=full_page)
    print(f"  [OK] {target.name}")
    return target


def capture_app(page: Page, base: str, out: Path) -> None:
    page.goto(f"{base}/app")
    settle(page)
    shot(page, out, "01-workspace")

    first_doc = page.locator("a[href^='/docs/view/']").first
    if first_doc.count():
        page.goto(base + first_doc.get_attribute("href"))
        settle(page)
        shot(page, out, "02-reader")

    page.goto(f"{base}/chat")
    settle(page)
    box = page.locator("textarea:visible").first
    if box.count():
        box.fill("¿Cómo se gestionan los reintentos y los errores de los webhooks?")
        page.locator("#send-button").click()
        page.wait_for_timeout(6000)
    shot(page, out, "03-chat")

    page.goto(f"{base}/bundles")
    settle(page)
    compile_btn = page.get_by_role("button", name=re.compile("compil", re.I)).first
    if compile_btn.count():
        compile_btn.click()
        settle(page, 1000)
    shot(page, out, "04-bundler")

    for step, route in (("05-agents", "/agents"), ("06-settings", "/settings"), ("07-knowledge-health", "/knowledge-health")):
        page.goto(base + route)
        settle(page)
        shot(page, out, step)


def capture_landing(page: Page, base: str, out: Path) -> None:
    page.set_viewport_size(VIEWPORT)
    for theme in ("light", "dark"):
        page.goto(f"{base}/")
        page.evaluate(f"document.documentElement.setAttribute('data-theme','{theme}')")
        settle(page, 400)
        shot(page, out, f"landing-{theme}")
    page.goto(f"{base}/")
    page.evaluate("document.documentElement.setAttribute('data-theme','light')")
    settle(page, 400)
    cycle = page.locator("#como-funciona")
    if cycle.count():
        cycle.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        cycle.screenshot(path=str(out / "landing-cycle-light.png"))
        print("  [OK] landing-cycle-light.png")
    page.locator("#sandbox").scroll_into_view_if_needed()
    page.locator("#sb-run").click()
    page.wait_for_selector("#sb-result .cf-hit", timeout=10000)
    page.locator("#sandbox").screenshot(path=str(out / "landing-sandbox.png"))
    print("  [OK] landing-sandbox.png")

    for theme in ("light", "dark"):
        page.goto(f"{base}/docs/guias/documentar-con-la-skill")
        page.evaluate(f"document.documentElement.setAttribute('data-theme','{theme}')")
        settle(page, 400)
        shot(page, out, f"docs-skill-{theme}")

    page.set_viewport_size(MOBILE_VIEWPORT)
    for route, prefix in (("/", "landing-mobile"), ("/docs/guias/documentar-con-la-skill", "docs-skill-mobile")):
        for theme in ("light", "dark"):
            page.goto(f"{base}{route}")
            page.evaluate(f"document.documentElement.setAttribute('data-theme','{theme}')")
            settle(page, 400)
            shot(page, out, f"{prefix}-{theme}")
    page.set_viewport_size(VIEWPORT)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--out", default="public/docs/screenshots", type=Path)
    parser.add_argument("--chrome", default=None, help="Path to a Chrome/Chromium executable (default: Playwright's browser).")
    parser.add_argument("--vendor", default=None, type=Path, help="Offline mode: dir with npm packages replacing CDN assets.")
    parser.add_argument("--scale", default=1.5, type=float, help="deviceScaleFactor (1.5 ≈ high resolution, moderate size).")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        launch: dict[str, object] = {"headless": True, "args": ["--no-sandbox", "--font-render-hinting=none"]}
        if args.chrome:
            launch["executable_path"] = args.chrome
        browser = pw.chromium.launch(**launch)
        context = browser.new_context(viewport=VIEWPORT, device_scale_factor=args.scale, locale="es-CO", color_scheme="dark")
        context.add_init_script("localStorage.setItem('contextforge_theme','dark')")
        page = context.new_page()
        install_vendor_routes(page, args.vendor)
        inject_prebuilt_tailwind(page, args.vendor)
        print("App screens:")
        capture_app(page, args.base_url, args.out)
        print("Landing:")
        capture_landing(page, args.base_url, args.out)
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
