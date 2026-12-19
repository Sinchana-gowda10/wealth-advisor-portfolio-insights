"""Capture README screenshots of the built site with Playwright. Usage: python scripts/screenshots.py"""
import functools
import http.server
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img" / "screenshots"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "site")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/index.html"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1366, "height": 860})
        pg.goto(url + "#/overview"); pg.wait_for_timeout(900)
        pg.screenshot(path=str(OUT / "06_onboarding_tour.png"))
        pg.click("#tour-skip"); pg.wait_for_timeout(300)
        pg.screenshot(path=str(OUT / "01_book_overview.png"))
        pg.goto(url + "#/alerts"); pg.wait_for_timeout(400)
        pg.screenshot(path=str(OUT / "02_drift_alerts.png"))
        hid = pg.locator("[data-household]").first.get_attribute("data-household")
        pg.goto(url + f"#/household/{hid}"); pg.wait_for_timeout(900)
        pg.locator('.term[data-term="sharpe"]').first.hover(); pg.wait_for_timeout(200)
        pg.screenshot(path=str(OUT / "03_household_view.png"), full_page=True)
        pg.mouse.move(0, 0)
        pg.goto(url + f"#/proposal/{hid}"); pg.wait_for_timeout(400)
        pg.screenshot(path=str(OUT / "04_rebalance_proposal.png"))
        pg.goto(url + "#/help"); pg.wait_for_timeout(300)
        pg.screenshot(path=str(OUT / "05_help_center.png"))
        pg.goto(url + "#/glossary"); pg.wait_for_timeout(300)
        pg.screenshot(path=str(OUT / "07_glossary.png"))
        b.close()
    srv.shutdown()
    print("screenshots:", sorted(x.name for x in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
