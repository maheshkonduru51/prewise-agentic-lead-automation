"""Offline acceptance check with a disposable DB and production web assets."""

import os
import socket
import tempfile
import threading
from pathlib import Path

import uvicorn
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import expect, sync_playwright


def smoke(folder, capture=None):
    os.environ.update(
        LLM_MODE="mock",
        DATABASE_URL="sqlite:///" + (Path(folder) / "browser.db").as_posix(),
    )
    from backend.api import app
    from backend.db import Base, engine

    Base.metadata.create_all(engine)
    app.mount("/assets", StaticFiles(directory="frontend/dist/assets"))

    @app.get("/{path:path}")
    def spa(path: str):
        return FileResponse("frontend/dist/index.html")

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = "http://127.0.0.1:" + str(sock.getsockname()[1])
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(
        target=server.run, kwargs={"sockets": [sock]}, daemon=True
    )
    thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page()
            if capture:
                capture(page, url)
                browser.close()
                return
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            expect(page.get_by_text("Follow your first enquiry")).to_be_visible()
            page.get_by_text("Open playground").click()
            for case, route in [
                ("C01", "follow-up"),
                ("C02", "park"),
                ("C03", "consult"),
                ("C04", "review"),
            ]:
                source = {"C01": "Website", "C02": "Instagram", "C03": "Website", "C04": "CRM"}[case]
                page.get_by_role("button", name=source, exact=True).click()
                page.get_by_label("Synthetic case").select_option(case)
                page.get_by_role("button", name="Run workflow").click()
                expect(
                    page.locator("dd").get_by_text(route, exact=True).first
                ).to_be_visible()
                if case == "C02":
                    expect(page.get_by_text("explicit low commercial intent", exact=True)).to_be_visible()
            page.get_by_text("Open lead").click()
            expect(page.get_by_text("Human review", exact=True)).to_be_visible()
            page.goto(url + "/play")
            page.get_by_role("button", name="Switch theme").click()
            expect(page.locator("html")).to_have_attribute("data-theme", "dark")
            page.get_by_role("button", name="CRM", exact=True).click()
            page.get_by_label("CRM record ID").fill("sample-501")
            page.get_by_role("button", name="Run workflow").click()
            expect(page.get_by_text("Open lead")).to_be_visible()
            page.get_by_role("button", name="Switch theme").click()
            for width in [1440, 820, 390]:
                page.set_viewport_size({"width": width, "height": 900})
                for path, title in [
                    ("/", "Lead operations"),
                    ("/leads", "Lead management"),
                    ("/leads/1", "Taylor Demo"),
                    ("/play", "Incoming enquiries"),
                    ("/evaluation", "Evaluation centre"),
                    ("/system", "System & audit"),
                ]:
                    page.goto(url + path)
                    expect(page.locator("h1").first).to_have_text(title)
                    page.wait_for_timeout(250)
                    assert page.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    ), (path, width)
                    if width == 1440 and path == "/":
                        page.screenshot(path=".cache/dashboard.png")
            assert not errors, errors
            browser.close()
            print("Passed four routes, six pages and three viewport sizes")
    finally:
        server.should_exit = True
        thread.join(5)
        engine.dispose()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        smoke(folder)
