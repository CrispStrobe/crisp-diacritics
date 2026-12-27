"""Verify every JSON field on the local site against the standalone C++ binary."""
import json
from pathlib import Path
import subprocess
import sys
from playwright.sync_api import sync_playwright

import check
from check import ROOT
import hashlib


def validate(binary, poems, url):
    rows = []
    for pin in json.loads((ROOT / "dist/benchmark_arabic.json").read_text()).values():
        if not pin['counts'].get("lines"):
            continue
        slug = pin["url"].split("/")[-2]
        data = (Path(poems)/slug/'poem.json').read_bytes()
        if hashlib.sha256(data).hexdigest() != pin['sha256']:
            raise ValueError(slug)
        for line in json.loads(data)['abyat']:
            pair = [line[k].strip() for k in ('sadr', 'ajuz')]
            if all(pair):
                rows.append(pair)
    if len(rows) != 754:
        raise ValueError(len(rows))
    text = ''.join(a+' # '+b+'\n' for a,b in rows)
    expected = [json.loads(s) for s in subprocess.check_output([binary], input=text, text=True).splitlines()]
    negative = [[a, b+' كَ'*32] for (a,b),r in zip(rows,expected,strict=True) if r['status']=='exact']
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 360, "height": 850})
        page.on("pageerror",lambda e: print(e))
        page.goto(url,wait_until="networkidle")
        page.click("#analyseVerse")
        page.wait_for_selector("#prosody")
        page.locator("#prosody").screenshot(path="inspector.png")
        results = page.evaluate("""async lines => {
          const scanner = await (await import('./scan.mjs')).default();
          return lines.map(args=>JSON.parse(scanner.ccall("arud_scan","string",["string","string"],args)));
        }""",rows+negative)
        if results[:len(rows)] != expected:
            raise ValueError("native and browser results differ")
        n = sum(r['status']=='exact' for r in results[len(rows):])
        print(dict(parity=len(rows), synthetic_overlong=len(negative), false_accepts=n))
        if n:
            raise ValueError("accepted an overlong line")
        browser.close()


if __name__ == '__main__':
    validate(*sys.argv[1:])
