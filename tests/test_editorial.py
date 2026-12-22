from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
import functools, threading
from playwright.sync_api import sync_playwright

root = Path("vp-docs/.vitepress/dist").resolve()
assert (root / "index.html").exists()
class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        resolved = Path(super().translate_path(path))
        clean = Path(str(resolved)+".html")
        return str(clean if not resolved.exists() and clean.is_file() else resolved)
    def log_message(self, *args): pass
server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"
out = Path("editorial-screenshots")
out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, args=["--no-sandbox"])
    for width,height in [(1440,900),(390,844),(360,740),(320,568)]:
        ctx = browser.new_context(viewport={"width":width,"height":height},device_scale_factor=1,is_mobile=width<768,has_touch=width<768)
        ctx.route("https://fonts.googleapis.com/**", lambda route: route.abort())
        ctx.route("https://fonts.gstatic.com/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base, wait_until="domcontentloaded")
        page.locator(".prison-home").wait_for()
        assert page.locator(".prison-topic").count() == 8
        assert page.locator(".prison-topic-list a").count() == 244
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, "home overflow")
        page.wait_for_function("document.querySelector('.prison-feature img').naturalWidth > 0", timeout=20000)
        page.wait_for_function("document.querySelector('.VPNavBarTitle img.logo')?.naturalWidth > 0", timeout=10000)
        if width in (1440,390):
            page.screenshot(path=str(out / f"home-{width}.png"))
        page.locator(".prison-topic summary").first.click()
        assert page.locator(".prison-topic details").first.get_attribute("open") is not None
        page.locator(".prison-topic summary").first.click()
        page.locator(".prison-feature").click()
        page.locator(".vp-doc h1").wait_for(timeout=20000)
        assert "沃尔特拉" in page.locator(".vp-doc h1").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,"article overflow")
        assert page.locator(".vp-doc p").count() > 0
        page.get_by_role("button",name="大字",exact=True).click()
        assert page.locator(".vp-doc p").first.evaluate("(e)=>getComputedStyle(e).fontSize")=="20px"
        page.reload(wait_until="domcontentloaded")
        page.get_by_role("button",name="大字",exact=True).wait_for()
        page.wait_for_function("document.querySelector('.reading-controls button[aria-pressed=true]').textContent==='大字'")
        assert page.locator(".vp-doc p").first.evaluate("(e)=>getComputedStyle(e).fontSize")=="20px"
        page.get_by_role("button",name="特大",exact=True).click()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,"large text overflow")
        page.get_by_role("button",name="标准",exact=True).click()
        if width in (1440,390):
            page.screenshot(path=str(out / f"article-{width}.png"))
        page.goto(base+"/cat-travel", wait_until="domcontentloaded")
        assert "监狱旅游" in page.locator(".vp-doc h1").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,"category overflow")
        assert not errors, (width,errors)
        print(f"PASS {width}x{height}: homepage, 244 original entries, expandable topics, article & category; no horizontal overflow", flush=True)
        ctx.close()
    browser.close()
