"""End-to-end headless browser verification for the static playground in build/.

Skips cleanly when Playwright or a Chromium binary is unavailable (e.g. minimal
Python-only CI), and runs full font-loading, UI, deep-link, CSP, and mobile
overflow checks whenever Playwright + Chrome/Chromium are installed.
"""

import hashlib
import http.server
import json
import os
import unicodedata
import shutil
import subprocess
import tempfile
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
    if os.environ.get("CHROME_BIN"):
        return os.environ["CHROME_BIN"]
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
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _QuietHandler)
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
        page.on("pageerror", lambda e: console_msgs.append(str(e)))
        page.on("console", lambda m: console_msgs.append(f"{m.type}: {m.text}"))
        page.on("requestfailed", lambda r: net_errs.append(f"{r.url}: {r.failure}"))
        page.on("response", lambda r: net_errs.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        page.goto(f"http://127.0.0.1:{self.port}{path}", wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")
        page.set_default_timeout(8_000)
        self.addCleanup(page.close)
        self.addCleanup(self.assertEqual, console_msgs, [])
        self.addCleanup(self.assertEqual, net_errs, [])
        return page

    def test_arabic_vowels_verse_and_export(self):
        page = self.open_page("/arabic.html", viewport={"width": 320, "height": 812})
        raw = "كتاب \u200f  جيد"
        page.fill("#draft", raw)
        self.assertEqual(page.text_content("#reading"), "كتاب جيد")
        self.assertTrue(page.evaluate("document.fonts.check('30px CrispProse')"))
        page.click("#convert")
        page.wait_for_selector("#marked", timeout=30000)
        marked = page.input_value("#marked")
        self.assertRegex(marked, "[ً-ْ]")
        page.click("#scan")
        self.assertEqual(page.input_value("#draft"), marked)
        page.click("#sample")
        page.evaluate("() => document.fonts.ready")
        self.assertTrue(page.evaluate("document.fonts.check('30px Poetry')"))
        self.assertIn("   ", page.text_content("#reading"))
        self.assertFalse(page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
        page.click("#prose")
        self.assertEqual(page.input_value("#draft"), raw)
        page.fill("#draft", "إِنَّ الْكِتَابَ جَيِّدٌ")
        page.click("#inspect")
        self.assertIn("Shadda", page.inner_text("#codes"))
        self.assertIn("Fatha", page.inner_text("#codes"))
        page.keyboard.press("Escape")
        page.click("#strip-marks")
        self.assertEqual(page.input_value("#draft"), "إن الكتاب جيد")
        page.click("#undo-draft")
        self.assertEqual(page.input_value("#draft"), "إِنَّ الْكِتَابَ جَيِّدٌ")
        page.evaluate("""Object.defineProperty(navigator,'clipboard',{value:{
          writeText: async text => {window.copiedLink = text;}
        }})""")
        page.select_option("#font", "arabic")
        page.check("#reduced")
        page.click("#share-arabic")
        fragment = page.evaluate("location.hash")
        self.assertTrue(fragment.startswith("#prose?"))
        second = self.open_page("/arabic.html" + fragment, viewport={"width": 320, "height": 812})
        self.assertEqual(second.input_value("#draft"), "إِنَّ الْكِتَابَ جَيِّدٌ")
        self.assertEqual(second.input_value("#font"), "arabic")
        self.assertTrue(second.is_checked("#reduced"))
        second.click("#css-arabic")
        css = second.inner_text("#snippet")
        self.assertIn("TashkeelKitab.woff2", css)
        self.assertIn('"ss01" 1;', css)
        second.click("#dismiss")
        second.select_option("#font", "prose")
        second.uncheck("#reduced")
        second.fill("#draft", "عَنْ أَبَانَ بْنِ")
        second.click("#check-marks")
        second.wait_for_selector("#mark-differences:visible", timeout=30000)
        self.assertIn("2 of 3 marked words", second.inner_text("#mark-score"))
        self.assertFalse(second.eval_on_selector("#modal", "el => el.scrollWidth > el.clientWidth"))
        second.click("#dismiss")
        second.fill("#draft", "كتب")
        second.eval_on_selector("#draft", "el => el.setSelectionRange(1, 1)")
        second.click("#keyboard-toggle")
        second.locator('#keys [aria-label="Fatha"]').click()
        self.assertEqual(second.input_value("#draft"), "كَتب")
        second.click("#undo-draft")
        self.assertEqual(second.input_value("#draft"), "كتب")
        second.fill("#draft", "عن  أَبَانَ  بن")
        second.click("#review")
        second.wait_for_selector("#suggestions input", timeout=30000)
        self.assertEqual(second.input_value("#dialog-text"), "عن  أَبَانَ  بن")
        self.assertEqual(second.locator("#suggestions input").count(), 2)
        second.locator("#suggestions").get_by_role("button", name="Select all", exact=True).click()
        self.assertIn("2 selected", second.inner_text("#suggestions"))
        self.assertEqual(second.input_value("#dialog-text"), "عَنْ  أَبَانَ  بْنِ")
        with second.expect_download() as downloaded:
            second.click("#save-dialog")
        self.assertEqual(downloaded.value.path().read_bytes(), "عَنْ  أَبَانَ  بْنِ".encode())
        second.locator("#suggestions").get_by_role("button", name="Clear", exact=True).click()
        self.assertEqual(second.input_value("#dialog-text"), "عن  أَبَانَ  بن")
        self.assertFalse(second.eval_on_selector("#modal", "el => el.scrollWidth > el.clientWidth"))
        second.click("#dismiss")
        second.fill("#draft", "كِتَابٌ\u06D6")
        second.select_option("#remove-some", "vowels")
        self.assertEqual(second.input_value("#draft"), "كتاب\u06D6")
        second.click("#undo-draft")
        self.assertEqual(second.input_value("#draft"), "كِتَابٌ\u06D6")
        second.set_input_files(
            "#file-input",
            {"name": "sample.txt", "mimeType": "text/plain", "buffer": "\ufeffعن أبان بن\r\nسطر".encode("utf-8")},
        )
        second.wait_for_function("() => document.getElementById('status').textContent.includes('Loaded sample.txt.')")
        self.assertEqual(second.input_value("#draft"), "عن أبان بن\nسطر")
        second.click("#undo-draft")
        self.assertEqual(second.input_value("#draft"), "كِتَابٌ\u06D6")
        second.select_option("#arabic-sample", "1")
        self.assertEqual(second.input_value("#draft"), "عن أبان بن عثمان عن أبيه")
        second.click("#undo-draft")
        self.assertEqual(second.input_value("#draft"), "كِتَابٌ\u06D6")
        second.fill("#draft", "mar7aba keef 7alak")
        self.assertFalse(second.is_disabled("#from-latin"))
        second.click("#from-latin")
        second.wait_for_function("() => document.getElementById('status').textContent.includes('Converted Latin-script Arabic.')", timeout=30000)
        self.assertEqual(second.input_value("#draft"), "مرحبا كيف حالك")
        self.assertTrue(second.is_disabled("#from-latin"))
        second.click("#undo-draft")
        self.assertEqual(second.input_value("#draft"), "mar7aba keef 7alak")
        second.evaluate("""Object.defineProperty(navigator,'clipboard',{value:{
          writeText: async text => {window.copiedDraft = text;}
        }})""")
        second.click("#copy-draft")
        self.assertEqual(second.evaluate("window.copiedDraft"), "mar7aba keef 7alak")
        second.click("#read-toggle")
        self.assertEqual(second.get_attribute("#read-toggle", "aria-pressed"), "true")
        self.assertTrue(second.is_hidden("#draft"))
        self.assertTrue(second.is_hidden("#keyboard-toggle"))
        self.assertTrue(second.is_visible("#reading"))
        second.click("#read-toggle")
        self.assertEqual(second.get_attribute("#read-toggle", "aria-pressed"), "false")
        self.assertTrue(second.is_visible("#draft"))
        self.assertTrue(second.is_visible("#keyboard-toggle"))
        # Arabic Check marks strips recitation signs before prediction so words carrying them are scored.
        second.fill("#draft", "عَنْ أَبَانِ\u06D6 بْنِ")
        second.click("#check-marks")
        second.wait_for_function("() => document.getElementById('mark-score').textContent.includes('of 3 marked words')", timeout=30000)
        self.assertIn("3 of 3 marked words", second.inner_text("#mark-score"))
        second.click("#dismiss")
        second.click("#verse")
        self.assertTrue(second.is_hidden("#from-latin"))
        second.select_option("#arabic-sample", "1")
        self.assertEqual(len(second.input_value("#draft").splitlines()), 3)
        self.assertFalse(second.evaluate("document.documentElement.scrollWidth > window.innerWidth"))

    def test_verse_inspector(self):
        page = self.open_page("/arabic.html#verse", viewport={"width": 320, "height": 800})
        verse = page.input_value("#draft")
        page.click("#analyseVerse")
        page.wait_for_selector("#prosody", timeout=25000)
        self.assertIn("الطويل", page.inner_text("#verses"))
        self.assertIn("11010 1101010", page.inner_text("#verses"))
        self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
        page.select_option("#arabic-sample", "2")
        page.click("#analyseVerse")
        page.wait_for_selector("#prosody")
        self.assertIn("البسيط", page.inner_text("#verses"))
        page.fill("#draft", "كلام # كلام")
        self.assertTrue(page.is_hidden("#prosody"))
        page.click("#analyseVerse")
        page.wait_for_selector("#prosody")
        self.assertIn("supply vowels", page.inner_text("#verses"))
        page.fill("#draft", verse + "\n" + verse.replace(" # ", "   "))
        page.click("#analyseVerse")
        page.wait_for_selector("#prosody")
        self.assertEqual(page.inner_text("#verses").count("الطويل"), 2)
        page.click("#prose")
        self.assertTrue(page.is_hidden("#prosody"))
        self.assertTrue(page.is_hidden("#analyseVerse"))

    def test_arabic_preserves_mixed_text_and_pending_edits(self):
        page = self.open_page("/arabic.html")
        page.evaluate("""Object.defineProperty(navigator,'clipboard',{value:{
          writeText: async text => {window.copied = text;}
        }})""")
        original = "  كَتب\t\u200f   عن \u200f  أبان  بن، سَلَمَ\n📜  Latin  123"
        page.fill("#draft", original)
        page.evaluate("""() => {
          const send = Worker.prototype.postMessage;
          Worker.prototype.postMessage = function(message) {
            if (window.holdExport) {
              window.releaseExport = () => this.onmessage({
                data: { id: message.id, result: message.text }
              });
            } else send.call(this, message);
          };
        }""")
        page.click("#convert")
        page.wait_for_selector("#marked", timeout=30000)
        marked = page.input_value("#marked")
        self.assertTrue(marked.startswith("  كَتب\t\u200f   "))
        self.assertTrue(marked.endswith("، سَلَمَ\n📜  Latin  123"))
        self.assertIn(" \u200f  " + "أَبَانِ" + "  ", unicodedata.normalize("NFC", marked))
        self.assertNotEqual(marked, original)
        page.click("#copy-marked")
        self.assertEqual(page.evaluate("window.copied"), marked)
        with page.expect_download() as downloaded:
            page.click("#save-marked")
        self.assertEqual(downloaded.value.path().read_bytes(), marked.encode())
        page.evaluate("window.holdExport = true")
        page.click("#convert")
        self.assertTrue(page.is_disabled("#convert"))
        page.fill("#marked", "تَحْرِير")
        page.evaluate("() => window.releaseExport()")
        self.assertEqual(page.input_value("#marked"), "تَحْرِير")
        self.assertTrue(page.is_enabled("#convert"))

    def test_arabic_prose_default_uses_its_own_rules(self):
        page = self.open_page("/arabic.html", viewport={"width": 320, "height": 812})
        source = "عن أبان بن"
        page.fill("#draft", source)
        self.assertEqual(page.input_value("#font"), "prose")
        self.assertFalse(page.evaluate("""performance.getEntriesByType('resource').some(
            r => /TashkeelKitab|arabic[.]cdr/.test(r.name))"""))

        def export():
            page.click("#convert")
            page.wait_for_selector("#marked", timeout=30000)
            return unicodedata.normalize("NFC", page.input_value("#marked"))

        crisp = export()
        self.assertIn("أَبَانِ", crisp)
        page.select_option("#font", "arabic")
        self.assertTrue(page.is_hidden("#result"))
        original = export()
        self.assertIn("أَبَانَ", original)
        page.fill("#marked", "تَحْرِير")
        page.select_option("#font", "prose")
        self.assertTrue(page.is_visible("#result"))
        self.assertEqual(unicodedata.normalize("NFC", page.input_value("#marked")), crisp)
        self.assertEqual(page.text_content("#reading"), source)
        self.assertTrue(page.evaluate("async () => (await document.fonts.load('30px CrispProse')).length > 0"))
        self.assertIn("CrispProse", page.eval_on_selector("#reading", "e => getComputedStyle(e).fontFamily"))
        trial = export()
        self.assertIn("أَبَانِ", trial)
        self.assertEqual(page.input_value("#draft"), source)
        page.check("#reduced")
        self.assertTrue(page.is_hidden("#result"))
        page.uncheck("#reduced")
        self.assertEqual(page.input_value("#marked"), trial)
        page.click("#verse")
        self.assertTrue(page.is_hidden("#fontChoice"))
        page.click("#prose")
        self.assertEqual(page.input_value("#font"), "prose")
        page.select_option("#font", "arabic")
        self.assertEqual(page.input_value("#marked"), "تَحْرِير")
        self.assertFalse(page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))

    def test_arabic_navigation_credits_and_metrics(self):
        page = self.open_page("/", viewport={"width": 320, "height": 812})
        self.assertTrue(page.get_attribute("#nlp", "href").endswith("/nlp/#he"))
        page.click("#greek-tab")
        self.assertTrue(page.get_attribute("#nlp", "href").endswith("/nlp/#grc"))
        page.evaluate("() => document.fonts.ready")
        page.click("#arabic-tab")
        page.wait_for_selector("#prose-stats tr")
        self.assertEqual(page.text_content("#family"), "Crisp Tashkeel Prose")
        self.assertIn("48,616", page.inner_text("#prose-stats"))
        self.assertIn("657", page.inner_text("#verse-stats"))
        self.assertTrue(page.evaluate("Array.from(document.querySelectorAll('.metrics .scroll')).every(e => e.scrollWidth <= e.clientWidth)"))
        self.assertEqual(page.get_attribute("#woff", "href"), "./CrispTashkeelProse.woff2")
        self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
        page.click("#verse")
        self.assertEqual(page.get_attribute("#ttf", "href"), "./CrispArud.ttf")
        page.select_option("#verseFont", "poetry")
        self.assertIn("PoetryKitab", page.eval_on_selector("#reading", "e => getComputedStyle(e).fontFamily"))
        self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
        page.evaluate("() => document.fonts.ready")
        page.click('footer a[lang="de"]')
        page.wait_for_selector("#impressum")
        self.assertIn("postmaster@crispstro.be", page.inner_text(".provider"))
        self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_editing_inspector_features_and_tab_navigation(self):
        page = self.open_page()
        self.assertIn("words · 0 typed marks", page.inner_text("#counts"))
        self.assertTrue(page.is_disabled("#strip"))
        page.fill("#editor", "בָּרָא · ἦν · café")
        page.click("#inspect")
        self.assertEqual(page.locator("#codes .marked").count(), 3)
        self.assertIn("Qamats", page.inner_text("#codes"))
        page.fill("#result", "בְּרֵאשִׁית")
        self.assertIn("5 typed marks", page.inner_text("#summary"))
        page.keyboard.press("Escape")
        page.click("#strip")
        self.assertEqual(page.input_value("#editor"), "ברא · ἦν · café")
        page.click("#undo")
        self.assertEqual(page.input_value("#editor"), "בָּרָא · ἦν · café")
        page.select_option("#mode", "minimal")
        page.click('[data-flag="name"]')
        page.click('[data-color="amber"]')
        page.click("#css")
        css = page.inner_text("#snippet")
        self.assertIn("base-palette: 3;", css)
        self.assertIn('"ss01" 1, "ss04" 1;', css)
        page.click("#dismiss")
        self.assertTrue(page.is_hidden("#from-beta"))
        page.focus("#hebrew-tab")
        page.keyboard.press("ArrowRight")
        self.assertEqual(page.get_attribute("#greek-tab", "aria-selected"), "true")
        self.assertEqual(page.get_attribute("#editor", "lang"), "grc")
        page.fill("#editor", "mh=nin a)/eide, *)axilh=os")
        self.assertTrue(page.is_visible("#from-beta"))
        self.assertFalse(page.is_disabled("#from-beta"))
        page.click("#from-beta")
        self.assertEqual(page.input_value("#editor"), "μῆνιν ἄειδε, Ἀχιλῆος")
        self.assertTrue(page.is_disabled("#from-beta"))
        page.click("#undo")
        self.assertEqual(page.input_value("#editor"), "mh=nin a)/eide, *)axilh=os")
        page.set_input_files(
            "#file-input",
            {"name": "homer.txt", "mimeType": "text/plain", "buffer": "\ufeffεν αρχη\r\nην ο λογος".encode("utf-8")},
        )
        page.wait_for_function("() => document.getElementById('notice').textContent.includes('Loaded homer.txt.')")
        self.assertEqual(page.input_value("#editor"), "εν αρχη\nην ο λογος")
        page.click("#undo")
        self.assertEqual(page.input_value("#editor"), "mh=nin a)/eide, *)axilh=os")
        page.fill("#editor", "Ἐν ἀρχῇ ἦν ὁ λόγος · café")
        page.click("#inspect")
        self.assertIn("Iota subscript", page.inner_text("#codes"))
        page.click("#dismiss")
        page.select_option("#remove-some", "pitch")
        self.assertEqual(page.input_value("#editor"), "Ἐν ἀρχῃ ἠν ὁ λογος · café")
        page.click("#undo")
        self.assertEqual(page.input_value("#editor"), "Ἐν ἀρχῇ ἦν ὁ λόγος · café")
        page.click("#strip")
        self.assertEqual(page.input_value("#editor"), "Εν αρχη ην ο λογος · café")
        page.click('[data-flag="acute"]')
        page.click('[data-color="ink"]')
        page.click("#css")
        css = page.inner_text("#snippet")
        self.assertIn("base-palette: 1;", css)
        self.assertIn('"ss06" 1;', css)
        page.click("#dismiss")
        self.assertEqual(page.get_attribute("#ttf", "href"), "./PolytonicGentium.ttf")
        page.click("#hebrew-tab")
        self.assertEqual(page.input_value("#editor"), "בָּרָא · ἦν · café")
        self.assertEqual(page.get_attribute("#editor", "dir"), "rtl")
        self.assertTrue(page.is_checked('[data-flag="name"]'))
        loaded = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
        for family in ("Niqqud Noto", "Polytonic Gentium"):
            self.assertIn(family, loaded)

    def test_compare_sync_keyboard_and_undo(self):
        page = self.open_page()
        page.click('[data-scene="compare"]')
        text = "בראשית ברא אלהים את השמים ואת הארץ\n" * 24
        page.fill("#original", text)
        self.assertEqual(page.input_value("#editor"), text)
        page.eval_on_selector("#editor", "a => {a.scrollTop = 90; a.dispatchEvent(new Event('scroll'));}")
        self.assertGreater(page.eval_on_selector("#original", "el => el.scrollTop"), 0)
        page.click('[data-scene="editor"]')
        page.click("#clear-text")
        page.click("#undo")
        self.assertEqual(page.input_value("#editor"), text)
        page.fill("#editor", "אבג")
        page.eval_on_selector("#editor", "el => el.setSelectionRange(1,2)")
        page.click("#keyboard-toggle")
        page.locator('#keys [aria-label="מ"]').click()
        page.locator('#keys [aria-label="Qamats"]').click()
        self.assertEqual(page.input_value("#editor"), "אמָג")
        page.select_option("#sample", "3")
        self.assertIn("מזמור", page.input_value("#editor"))
        page.click("#undo")
        self.assertEqual(page.input_value("#editor"), "אמָג")

    def test_share_link_round_trip_and_bad_options(self):
        page = self.open_page('/#hebrew?mode=bad%22%5D&pal=constructor&sz=999&text=')
        self.assertEqual(page.input_value("#editor"), "")
        text = "מאימתי קורין את שמע\n? # &"
        page.fill("#editor", text)
        page.select_option("#mode", "minimal")
        page.click('[data-flag="name"]')
        page.click('[data-color="amber"]')
        page.focus("#size")
        page.keyboard.press("ArrowRight")
        size = page.input_value("#size")
        page.click('[data-scene="book"]')
        page.click("#share")
        fragment = page.evaluate("location.hash")
        self.assertTrue(fragment.startswith("#hebrew?"))
        second = self.open_page("/" + fragment)
        self.assertTrue(second.is_visible("#reader"))
        self.assertEqual(second.text_content("#reader"), text)
        second.click('[data-scene="editor"]')
        self.assertEqual(second.input_value("#editor"), text)
        self.assertEqual(second.input_value("#size"), size)
        self.assertTrue(second.is_checked('[data-flag="name"]'))
        self.assertEqual(second.input_value("#mode"), "minimal")
        self.assertEqual(second.get_attribute('[data-color="amber"]', "aria-pressed"), "true")

    def test_local_export_and_original_clipboard(self):
        page = self.open_page()
        # A local clipboard double also works on headless builds without OS clipboard integration.
        page.evaluate("""Object.defineProperty(navigator,'clipboard',{value:{
          writeText: async text => {window.copied = text;}
        }})""")
        resources = "performance.getEntriesByType('resource').map(e => e.name)"
        self.assertFalse(any(url.endswith((".cdr", "export-worker.js")) for url in page.evaluate(resources)))
        for language, text, marked in [
            ("hebrew", "תצוה", "תְצַוֶה"),
            ("greek", "εν ἀρχη ην ο λογος", "ἐν ἀρχῇ ἦν ὁ λόγος"),
        ]:
            page.click(f"#{language}-tab")
            if language == "hebrew":
                page.select_option("#mode", "minimal")
            page.fill("#editor", text)
            page.click("#copy")
            self.assertEqual(page.evaluate("window.copied"), text)
            page.click("#export")
            page.wait_for_selector("#result:visible", timeout=25000)
            converted = page.input_value("#result")
            self.assertEqual(unicodedata.normalize("NFC", converted), unicodedata.normalize("NFC", marked))
            page.click("#copy-result")
            self.assertEqual(page.evaluate("window.copied"), converted)
            if language == "greek":
                self.assertTrue(page.is_visible("#copy-beta"))
                page.click("#copy-beta")
                self.assertEqual(page.evaluate("window.copied"), "e)n a)rxh=| h)=n o( lo/gos")
            else:
                self.assertTrue(page.is_hidden("#copy-beta"))
            with page.expect_download() as downloaded:
                page.click("#save")
            self.assertEqual(downloaded.value.path().read_bytes(), converted.encode())
            page.click("#dismiss")
            self.assertEqual(page.input_value("#editor"), text)

    def test_review_selected_additions(self):
        for width, language, word, marked in [(320, "greek", "λογος", "λόγος"),
                                               (1100, "hebrew", "תצוה", "תְּצַוֶּה")]:
            page = self.open_page(viewport={"width": width, "height": 812})
            page.click(f"#{language}-tab")
            text = marked + ",  " + (word + ". ")*7
            page.fill("#editor", text)
            page.click("#review")
            page.wait_for_selector("#suggestions input", timeout=25000)
            self.assertEqual(page.input_value("#result"), text)
            self.assertEqual(page.locator("#suggestions strong").first.inner_text(), word)
            page.locator("#suggestions input").first.check()
            page.get_by_role("button", name="Next", exact=True).click()
            self.assertEqual(page.locator("#suggestions input").count(), 1)
            page.get_by_role("button", name="Previous", exact=True).click()
            self.assertTrue(page.locator("#suggestions input").first.is_checked())
            self.assertEqual(unicodedata.normalize("NFC", page.input_value("#result")),
                             unicodedata.normalize("NFC", text.replace(word, marked, 1)))
            page.get_by_role("button", name="Select all", exact=True).click()
            self.assertIn("7 selected", page.inner_text("#suggestions"))
            self.assertEqual(unicodedata.normalize("NFC", page.input_value("#result")),
                             unicodedata.normalize("NFC", text.replace(word, marked)))
            page.get_by_role("button", name="Clear", exact=True).click()
            self.assertEqual(page.input_value("#result"), text)
            self.assertTrue(page.eval_on_selector("#modal", "e => e.scrollWidth <= e.clientWidth"))
            page.click("#dismiss")
            self.assertEqual(page.input_value("#editor"), text)

    def test_local_mark_check_keeps_the_draft_and_uses_full_marks_with_flags(self):
        page = self.open_page(viewport={"width": 320, "height": 812})
        page.click("#check-marks")
        self.assertIn("pointed sample", page.inner_text("#hint"))
        page.click("#dismiss")
        for language, flag, text, original, prediction in [
            ("hebrew", "mishnah", "רַבִּי אֵינוּ הלל", "רַבִּי", "רְבִּי"),
            ("greek", "acute", "αὐτόν καὶ θεον ειδεν", "καὶ", "καί"),
        ]:
            page.click(f"#{language}-tab")
            page.fill("#editor", text)
            page.select_option("#mode", "raw")
            page.click(f'[data-flag="{flag}"]')
            page.click("#check-marks")
            page.wait_for_selector("#mark-differences:visible", timeout=25000)
            self.assertIn("1 of 2 marked words", page.inner_text("#mark-score"))
            cells = page.locator("#mark-differences tbody td").all_text_contents()
            self.assertEqual([unicodedata.normalize("NFC", t) for t in cells],
                             [unicodedata.normalize("NFC", t) for t in (original, prediction)])
            self.assertFalse(page.is_visible("#result"))
            if language == "greek":
                page.click("#check-pitch")
                page.wait_for_selector("#mark-score:visible")
                self.assertIn("of 2 accented words", page.inner_text("#mark-score"))
                page.click("#check-pitch")
                page.wait_for_selector("#mark-differences:visible")
                self.assertEqual(page.locator("#mark-differences tbody tr").count(), 1)
            self.assertFalse(page.eval_on_selector("#modal", "el => el.scrollWidth > el.clientWidth"))
            page.click("#dismiss")
            self.assertEqual(page.input_value("#editor"), text)
            self.assertEqual(page.input_value("#mode"), "raw")
            page.click("#inspect")
            self.assertFalse(page.is_visible("#mark-check"))
            page.click("#dismiss")

    def test_mobile_viewport_has_no_horizontal_overflow(self):
        page = self.open_page(viewport={"width": 375, "height": 812})
        for tab in ("hebrew", "greek"):
            page.click(f"#{tab}-tab")
            for width in (320, 375, 768, 900):
                page.set_viewport_size({"width": width, "height": 812})
                for scene in ("editor", "compare", "book"):
                    page.click(f'[data-scene="{scene}"]')
                    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                    self.assertFalse(overflow, f"Horizontal overflow at {width}px ({tab}, {scene})")

    def test_corpus_links_and_coverage(self):
        page = self.open_page("/#greek?works=dionysius", viewport={"width": 375, "height": 812})
        self.assertTrue(page.is_visible("#work-results"))
        self.assertEqual(page.locator("#work-results tbody tr").count(), 3)
        self.assertIn("Mystical Theology", page.inner_text("#work-results"))
        self.assertFalse(page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
        page.select_option("#corpus", "readers")
        self.assertIn("91,133", page.inner_text("#work-total"))
        page.fill("#work-filter", "Ammonius")
        self.assertEqual(page.locator("#work-results tbody tr:visible").count(), 1)
        self.assertIn("huggingface.co", page.get_attribute("#work-results tbody tr:visible a", "href"))
        page.select_option("#corpus", "fresh")
        self.assertIn("6.110", page.inner_text("#work-results"))
        self.assertEqual(page.locator("#work-results tbody tr").count(), 10)
        page.select_option("#corpus", "swete")
        self.assertEqual(page.input_value("#work-filter"), "")
        self.assertIn("Training source", page.inner_text("#work-results"))
        self.assertEqual(page.get_attribute("#corpus-link", "href"), "#greek?works=swete")
        page.click("#hebrew-tab")
        page.fill("#editor", "שלום")
        page.select_option("#corpus", "medieval_unpointed")
        self.assertIn("Coverage", page.inner_text("#work-results"))
        self.assertNotIn("Exact", page.inner_text("#work-results"))
        page.click("#corpus-link")
        self.assertEqual(page.input_value("#editor"), "שלום")
        page.select_option("#corpus", "mishnah")
        self.assertEqual(page.locator("#work-results tbody tr").count(), 61)
        page.select_option("#corpus", "kaufmann")
        self.assertIn("78.74% → 85.18%", page.inner_text("#work-total"))
        page.select_option("#corpus", "overview")
        page.click('#work-results a[href="#hebrew?works=medieval"]')
        self.assertEqual(page.input_value("#corpus"), "medieval")
        self.assertEqual(page.input_value("#editor"), "שלום")

    def test_dark_mode_and_preferences(self):
        page = self.open_page()
        self.assertEqual(page.evaluate("document.documentElement.dataset.theme"), "light")
        page.click("#clear-text")
        self.assertTrue(page.is_disabled("#review"))
        page.click("#theme-toggle")
        page.reload(wait_until="networkidle")
        self.assertEqual(page.get_attribute("#theme-toggle", "aria-pressed"), "true")
        self.assertEqual(page.evaluate("document.documentElement.dataset.theme"), "dark")
        with page.expect_navigation(wait_until="networkidle"):
            page.click("#arabic-tab")
        self.assertEqual(page.evaluate("document.documentElement.dataset.theme"), "dark")
        self.assertEqual(page.get_attribute("#theme-toggle", "title"), "Switch to light mode")
        page.evaluate("location.hash = '#verse'")
        self.assertEqual(page.get_attribute("#verse", "aria-pressed"), "true")
        page.evaluate("location.hash = '#prose'")
        self.assertEqual(page.get_attribute("#prose", "aria-pressed"), "true")
        page.click("#theme-toggle")
        self.assertEqual(page.evaluate("document.documentElement.dataset.theme"), "light")
        self.assertEqual(page.get_attribute("#theme-toggle", "title"), "Switch to dark mode")

    def test_ar_hq_adjudication_workbench(self):
        exp_dir = ROOT / "experiments" / "arabic-context"

        class _WorkbenchHandler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(exp_dir), **kwargs)

            def log_message(self, format, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _WorkbenchHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        page = None
        try:
            page = self.browser.new_page(accept_downloads=True)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(
                f"http://127.0.0.1:{port}/adjudicate_workbench.html",
                wait_until="networkidle",
            )

            span = "عن أَبَانَ بن"
            digest = hashlib.sha256(span.encode("utf-8")).hexdigest()
            queue = {
                "schema": 1,
                "purpose": "test",
                "sources": {
                    "sample_src": {
                        "pin": "test-pin",
                        "file": "sample.txt",
                        "sha256": digest,
                        "review": {
                            "outside_brackets": [
                                {
                                    "row": 7,
                                    "ref": "p.7",
                                    "text_sha256": digest,
                                    "unknown_internal_positions": 2,
                                    "unknown_final_positions": 3,
                                }
                            ]
                        },
                    }
                },
            }

            with tempfile.TemporaryDirectory() as tmp:
                queue_path = Path(tmp) / "sequence-review.json"
                queue_path.write_text(json.dumps(queue), encoding="utf-8")

                page.locator("#queue-file").set_input_files(str(queue_path))
                page.wait_for_function(
                    "document.querySelector('#anchor-header').textContent.includes('sample_src:outside_brackets:7')"
                )
                page.fill("#reviewer", "test-editor")

                # Fail-closed on SHA-256 mismatch
                page.fill("#span-input", "نص مختلف")
                page.wait_for_function(
                    "document.querySelector('#hash-status').textContent.includes('SHA-256 mismatch')"
                )
                self.assertTrue(page.is_hidden("#decision-bar"))

                # Exact pinned span unlocks adjudication
                page.fill("#span-input", span)
                page.wait_for_function(
                    "document.querySelector('#hash-status').textContent.includes('SHA-256 verified')"
                )
                self.assertTrue(page.is_visible("#decision-bar"))

                # Label first two unknown positions
                page.click('[data-decision="confirmed_absent"]')
                page.select_option("#mark-picker", "\u064e")
                page.click('[data-decision="confirmed_mark"]')
                self.assertIn("1 / 1 reviewed", page.inner_text("#progress"))

                with page.expect_download() as download_info:
                    page.click("#export-json")
                adj_path = Path(tmp) / "adjudications.json"
                download_info.value.save_as(str(adj_path))

                # Validate exported JSON with the fail-closed CLI validator
                proc = subprocess.run(
                    [
                        "node",
                        str(exp_dir / "adjudicate_review.mjs"),
                        "validate",
                        str(adj_path),
                        str(queue_path),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                totals = json.loads(proc.stdout)
                self.assertEqual(totals["reviewedAnchors"], 1)
                self.assertEqual(totals["confirmed_absent"], 1)
                self.assertEqual(totals["confirmed_mark"], 1)
                self.assertEqual(errors, [])
        finally:
            if page is not None:
                page.close()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
