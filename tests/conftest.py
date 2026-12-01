"""Fixtures compartilhadas: servidor local do site e páginas do Playwright."""
import functools
import http.server
import threading
from pathlib import Path
from urllib.parse import urlparse

import pytest
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent

DESKTOP = {"width": 1280, "height": 800}
MOBILE = {"width": 375, "height": 812}


# ---------------------------------------------------------------- HTML estático
@pytest.fixture(scope="session")
def html_text() -> str:
    return (ROOT / "index.html").read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def soup(html_text) -> BeautifulSoup:
    return BeautifulSoup(html_text, "html.parser")


# ---------------------------------------------------------------- servidor local
class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # não polui a saída dos testes
        pass

    def end_headers(self):
        # sem cache, para o navegador sempre pegar o CSS/JS atual
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


@pytest.fixture(scope="session")
def site_url():
    handler = functools.partial(_QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()


# ---------------------------------------------------------------- navegador
def _block_external(route):
    """Responde vazio a tudo que não é o servidor local (ex.: Google Fonts).

    Assim os testes rodam offline e não dependem de serviços de terceiros.
    """
    host = urlparse(route.request.url).hostname
    if host in ("127.0.0.1", "localhost"):
        route.continue_()
    else:
        route.fulfill(status=200, body="", content_type="text/css")


class SitePage:
    """Abre o site e guarda os erros de console/JS que aparecerem."""

    def __init__(self, browser, base_url):
        self.browser = browser
        self.base_url = base_url
        self.contexts = []

    def open(self, viewport=DESKTOP, reduced_motion=True, wait_ready=True, mobile=False):
        context = self.browser.new_context(
            viewport=viewport,
            reduced_motion="reduce" if reduced_motion else "no-preference",
            is_mobile=mobile,
            has_touch=mobile,
        )
        self.contexts.append(context)
        page = context.new_page()
        page.errors = []
        page.on("pageerror", lambda exc: page.errors.append(f"pageerror: {exc}"))
        page.on(
            "console",
            lambda msg: page.errors.append(f"console.{msg.type}: {msg.text}")
            if msg.type == "error"
            else None,
        )
        page.route("**/*", _block_external)
        page.goto(self.base_url)
        if wait_ready:
            page.wait_for_function("document.body.classList.contains('is-ready')", timeout=7000)
        return page

    def close(self):
        for context in self.contexts:
            context.close()


@pytest.fixture
def site(browser, site_url):
    helper = SitePage(browser, site_url)
    yield helper
    helper.close()


def scroll_to(page, y):
    """Rola de forma instantânea (o site usa scroll suave) e espera o evento de scroll."""
    page.evaluate(
        """y => { document.documentElement.style.scrollBehavior = 'auto'; window.scrollTo(0, y); }""",
        y,
    )
    page.wait_for_timeout(150)
