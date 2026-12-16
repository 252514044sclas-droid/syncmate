import os
import pytest

WEB_URL = os.getenv("SYNCMATE_WEB_URL", "http://localhost:5174")


def _get_chrome(width=1440, height=900):
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
    except ImportError:
        pytest.skip("selenium package not installed")

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument(f"--window-size={width},{height}")
    try:
        return webdriver.Chrome(options=opts)
    except Exception as exc:
        pytest.skip(f"ChromeDriver unavailable: {exc}")


def test_selenium_desktop_and_mobile_viewport():
    driver = _get_chrome(1440, 900)
    try:
        driver.get(WEB_URL)
        assert "SyncMate" in driver.title
        driver.set_window_size(390, 844)
        assert driver.execute_script("return document.documentElement.scrollWidth <= window.innerWidth + 2")
    finally:
        driver.quit()
