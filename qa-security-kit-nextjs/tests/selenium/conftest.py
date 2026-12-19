"""
Fixture bersama untuk uji E2E Selenium.

- Chrome headless; Selenium Manager (bawaan Selenium 4.6+) otomatis
  mencarikan chromedriver yang cocok, jadi tidak perlu dipasang manual.
- Saat sebuah tes gagal, screenshot dan HTML halaman disimpan ke
  tests/selenium/artifacts/ agar mudah ditelusuri dari laporan CI.
"""

import os
import re
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

ARTIFACTS = Path(__file__).parent / "artifacts"


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.environ.get("BASE_URL", "http://localhost:3000").rstrip("/")


@pytest.fixture
def driver():
    opts = Options()
    if os.environ.get("HEADED") != "1":  # HEADED=1 untuk melihat browser saat debug lokal
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1366,900")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--lang=id-ID")
    # Supaya error console JavaScript bisa dibaca oleh tes
    opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})

    # Opsional: CHROMEDRIVER=/path/ke/chromedriver untuk jaringan yang memblokir
    # unduhan otomatis Selenium Manager (mis. jaringan kantor dengan proxy ketat)
    driver_path = os.environ.get("CHROMEDRIVER")
    service = Service(executable_path=driver_path) if driver_path else Service()

    drv = webdriver.Chrome(options=opts, service=service)
    drv.set_page_load_timeout(30)
    yield drv
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        drv = item.funcargs.get("driver")
        if drv is not None:
            ARTIFACTS.mkdir(parents=True, exist_ok=True)
            name = re.sub(r"[^\w.-]", "_", item.nodeid)
            drv.save_screenshot(str(ARTIFACTS / f"{name}.png"))
            (ARTIFACTS / f"{name}.html").write_text(drv.page_source, encoding="utf-8")
