"""Cross-check the optional Arabic web worker against the same native Q8 model."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright


def main(url, embed):
    sys.path.insert(0, str(embed / "tools/diacritics"))
    from engine import Diacritizer
    native = Diacritizer(str(embed / "dia-build/libcrispembed-diacritizer.so"), "dist/arabic-q8_0.gguf")
    texts = [
        "ذهب الرجل إلى السوق",
        "قَال محمد، إنما الأعمال بالنيات! ٢٠٢٦",
        "مُحَمَّدٌ # أَحْمَدُ\nكتب زيد إلى عمرو",
        "من طلب العلم وجد الطريق " * 9,
    ]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width":360, "height":820})
            requests, errors = [], []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: print(m.text[:300]) if m.type == "error" else None)
            page.context.on("request", lambda r: requests.append(r.url))
            page.goto(url, wait_until="networkidle")
            assert not any(u.endswith(".gguf") for u in requests)
            for i, text in enumerate(texts):
                page.fill("#draft", text)
                if i == 0:
                    page.click("#convert")
                    page.wait_for_selector("#marked")
                    page.fill("#marked", "نسختي")
                page.click("#neural")
                page.wait_for_selector("#neural:enabled", timeout=90000)
                assert page.is_visible("#comparison"), page.inner_text("#status")
                assert page.input_value("#draft") == text
                expected = native.restore(text, 1)
                result = page.input_value("#suggestion")
                assert result == expected, (i, result[:90], expected[:90])
                if i == 0:
                    assert page.input_value("#marked") == "نسختي"
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.screenshot(path="neural.png")
            assert len([u for u in requests if u.endswith(".gguf")]) == 1
            page.fill("#draft", "ك" * 2049)
            page.click("#neural")
            assert page.is_hidden("#comparison") and "2,048" in page.inner_text("#status")
            page.fill("#draft", texts[0])
            page.click("#neural")
            page.click("#verse")
            assert page.is_hidden("#neural") and page.is_hidden("#comparison")
            assert not errors, errors
            browser.close()
            print(f"{len(texts)} native matches, protected draft, mobile layout and bounds passed")
    finally:
        native.close()


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]).resolve())
