"""End-to-end headless browser verification for the static playground in build/.

Skips cleanly when Playwright or a Chromium binary is unavailable (e.g. minimal
Python-only CI), and runs full font-loading, UI, deep-link, CSP, and mobile
overflow checks whenever Playwright + Chrome/Chromium are installed.
"""

import http.server
import shutil
import socketserver
import subprocess
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


def find_browser():
    for candidate in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if Path(candidate).exists():
            return candidate
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


BROWSER_PATH = find_browser()


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BUILD), **kwargs)

    def log_message(self, format, *args):
        pass


@unittest.skipIf(sync_playwright is None or BROWSER_PATH is None, "Playwright or Chrome/Chromium not installed")
class PlaygroundSiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (BUILD / "index.html").exists():
            subprocess.run(["npm", "run", "build"], cwd=ROOT, check=True)
        cls.server = socketserver.TCPServer(("127.0.0.1", 0), _QuietHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=BROWSER_PATH, headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def open_page(self, path="/", viewport=None):
        page = self.browser.new_page(viewport=viewport or {"width": 1280, "height": 900})
        console_msgs, net_errs = [], []
        page.on("console", lambda m: console_msgs.append(f"{m.type}: {m.text}"))
        page.on("requestfailed", lambda r: net_errs.append(f"{r.url}: {r.failure}"))
        page.on("response", lambda r: net_errs.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        page.goto(f"http://127.0.0.1:{self.port}{path}", wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        return page, console_msgs, net_errs

    def test_hebrew_and_greek_controls_css_and_codepoints(self):
        page, console_msgs, net_errs = self.open_page()
        try:
            self.assertEqual(page.locator("#heb-hero-badge").inner_text(), "0 marks in DOM")
            self.assertIn("words · 0 marks", page.locator("#heb-pg-badge").inner_text())

            # Strip Marks on pointed Hebrew
            page.fill("#heb-hero-input", "בְּרֵאשִׁית בָּרָא אֱלֹהִים")
            self.assertNotEqual(page.locator("#heb-hero-badge").inner_text(), "0 marks in DOM")
            page.click("#heb-hero-strip")
            self.assertEqual(page.locator("#heb-hero-input").input_value(), "בראשית ברא אלהים")
            self.assertEqual(page.locator("#heb-hero-badge").inner_text(), "0 marks in DOM")

            # Combinable stylistic sets + Live CSS Generator
            page.click("[data-heb-mode='mode-minimal']")
            page.click("[data-heb-flag='mode-name']")
            page.click("[data-heb-pgpal='pal-amber']")
            hcss = page.locator("#heb-css-code").inner_text()
            self.assertIn("base-palette: 3;", hcss)
            self.assertIn('font-feature-settings: "ss01" 1, "ss04" 1;', hcss)

            # Codepoint inspector
            page.fill("#heb-cp-paste", "בָּרָא")
            self.assertEqual(page.locator("#heb-cp-codes .cp-code.is-mark").count(), 3)

            # Side-by-side scroll sync
            page.click("[data-heb-scene='compare']")
            long_heb = "\n".join(["בראשית ברא אלהים את השמים ואת הארץ"] * 12)
            page.fill("#heb-cmp-auto", long_heb)
            synced = page.evaluate("""() => {
              const a = document.getElementById('heb-cmp-auto');
              const b = document.getElementById('heb-cmp-plain');
              a.scrollTop = 60;
              a.dispatchEvent(new Event('scroll'));
              return b.scrollTop;
            }""")
            self.assertGreater(synced, 0)

            # Keyboard tablist navigation to Greek
            page.locator("[data-lang-tab='hebrew']").focus()
            page.keyboard.press("ArrowRight")
            self.assertFalse(page.locator("#panel-greek").evaluate("el => el.classList.contains('hidden')"))
            self.assertEqual(page.locator("[data-lang-tab='greek']").get_attribute("aria-selected"), "true")

            # Greek Strip Marks + Codepoint inspector + Live CSS
            page.fill("#grk-hero-input", "Ἐν ἀρχῇ ἦν ὁ λόγος")
            page.click("#grk-hero-strip")
            self.assertEqual(page.locator("#grk-hero-input").input_value(), "Εν αρχη ην ο λογος")
            page.fill("#grk-cp-paste", "λόγος")
            self.assertEqual(page.locator("#grk-cp-codes .cp-code.is-mark").count(), 1)
            page.click("[data-grk-flag='mode-acute']")
            page.click("[data-grk-pgpal='pal-ink']")
            gcss = page.locator("#grk-css-code").inner_text()
            self.assertIn("base-palette: 1;", gcss)
            self.assertIn('font-feature-settings: "ss06" 1;', gcss)

            loaded = page.evaluate("() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
            self.assertIn("Niqqud Noto", loaded)
            self.assertIn("Polytonic Gentium", loaded)
            self.assertEqual(console_msgs, [])
            self.assertEqual(net_errs, [])
        finally:
            page.close()

    def test_share_link_round_trip(self):
        page, console_msgs, net_errs = self.open_page()
        page2 = None
        try:
            page.fill("#heb-pg-text", "מאימתי קורין את שמע")
            page.click("[data-heb-scene='book']")
            page.click("[data-heb-mode='mode-minimal']")
            page.click("[data-heb-flag='mode-name']")
            page.click("[data-heb-pgpal='pal-amber']")
            page.click("#heb-pg-share")
            shared_hash = page.evaluate("() => location.hash")
            self.assertTrue(shared_hash.startswith("#hebrew?"))

            page2, c2, n2 = self.open_page(f"/{shared_hash}")
            self.assertEqual(page2.locator("#heb-pg-text").input_value(), "מאימתי קורין את שמע")
            self.assertFalse(page2.locator("#heb-scene-book").evaluate("el => el.classList.contains('hidden')"))
            hcss = page2.locator("#heb-css-code").inner_text()
            self.assertIn("base-palette: 3;", hcss)
            self.assertIn('"ss01" 1, "ss04" 1', hcss)
            self.assertEqual(console_msgs + c2, [])
            self.assertEqual(net_errs + n2, [])
        finally:
            page.close()
            if page2 is not None:
                page2.close()

    def test_mobile_viewport_has_no_horizontal_overflow(self):
        page, console_msgs, net_errs = self.open_page(viewport={"width": 375, "height": 812})
        try:
            for tab in ("hebrew", "greek"):
                page.click(f"[data-lang-tab='{tab}']")
                overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
                self.assertFalse(overflow, f"Horizontal overflow on mobile 375px ({tab})")
            self.assertEqual(console_msgs, [])
            self.assertEqual(net_errs, [])
        finally:
            page.close()

    def test_dark_mode_toggle(self):
        page, console_msgs, net_errs = self.open_page()
        try:
            self.assertEqual(page.evaluate("() => document.documentElement.dataset.theme"), "light")
            page.click("#theme-toggle")
            self.assertEqual(page.evaluate("() => document.documentElement.dataset.theme"), "dark")
            self.assertEqual(page.locator("#theme-toggle").get_attribute("aria-pressed"), "true")
            page.click("#theme-toggle")
            self.assertEqual(page.evaluate("() => document.documentElement.dataset.theme"), "light")
            self.assertEqual(console_msgs, [])
            self.assertEqual(net_errs, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
