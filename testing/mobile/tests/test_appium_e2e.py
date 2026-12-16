import os
import pytest

APPIUM_URL = os.getenv("APPIUM_SERVER_URL", "http://127.0.0.1:4723")


def _get_driver():
    try:
        from appium import webdriver
        from appium.options.android import UiAutomator2Options
    except ImportError:
        pytest.skip("Appium-Python-Client not installed")

    options = UiAutomator2Options()
    options.platform_name = "Android"
    options.automation_name = "UiAutomator2"
    options.app_package = "com.example.syncmate"
    options.app_activity = "com.example.syncmate.MainActivity"
    try:
        return webdriver.Remote(APPIUM_URL, options=options)
    except Exception as exc:
        pytest.skip(f"Appium server/device unavailable: {exc}")


def test_appium_app_launch_and_welcome_screen():
    driver = _get_driver()
    try:
        assert driver.current_package == "com.example.syncmate"
    finally:
        driver.quit()
