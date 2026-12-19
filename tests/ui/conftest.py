"""Serve the built site over HTTP for Playwright tests."""
import functools
import http.server
import socketserver
import threading

import pytest

from wealth.config import SITE


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def site_url():
    if not (SITE / "data" / "app_data.js").exists():
        from wealth import build_site
        build_site.main()
    handler = functools.partial(_Quiet, directory=str(SITE))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


@pytest.fixture
def open_app(page, site_url):
    """open_app('#/alerts') opens a route with the onboarding tour already dismissed."""
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

    def _open(route="#/overview", tour_done=True):
        if tour_done:
            page.add_init_script("window.localStorage.setItem('mwp_tour_done', '1');")
        page.goto(f"{site_url}/index.html{route}")
        page.wait_for_selector("#app h1")
        return page

    _open.errors = errors
    return _open
