import json
import time
import schedule
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

FIREFOX_TOR_PROXY = "127.0.0.1:9050"

CONFIG_FILE = "config.json"

TARGET_URL = "http://ransomxifxwc5eteopdobynonjctkxxvap77yqifu2emfbecgbqdw6qd.onion/"

def load_existing_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def fetch_cookies_with_selenium():
    options = Options()
    options.headless = False
    options.set_preference("network.proxy.type", 1)
    options.set_preference("network.proxy.socks", "127.0.0.1")
    options.set_preference("network.proxy.socks_port", 9050)

    driver = webdriver.Firefox(options=options)

    try:
        print(f"{TARGET_URL} connecting...")
        driver.get(TARGET_URL)

        WebDriverWait(driver, 60).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(5)

        cookies = driver.get_cookies()

        if not cookies:
            print("No cookies detected")
            return None

        cookie_dict = {cookie["name"]: cookie["value"] for cookie in cookies}
        print(f"Crawled cookies: {cookie_dict}")

        return cookie_dict

    except Exception as e:
        print(f"Selenium cookie crawling error: {e}")
        return None

    finally:
        driver.quit()

def save_cookies_to_config(cookies):
    if not cookies:
        print("No cookie values to save.")
        return

    config = load_existing_config()

    site_key = TARGET_URL.replace("http://", "").replace("/", "")
    config[site_key] = {
        "method": "cookie",
        "cookies": cookies
    }

    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)
        print(f"Cookie data saved to {CONFIG_FILE}")
    except Exception as e:
        print(f"Error saving config.json: {e}")

def job():
    print(f"Crawling cookies from {TARGET_URL} using Selenium...")
    cookies = fetch_cookies_with_selenium()

    if cookies:
        save_cookies_to_config(cookies)
    else:
        print("Failed to save cookies. Please try again.")

job()

schedule.every(5).minutes.do(job)

if __name__ == "__main__":
    print("Starting cookie crawler (runs automatically every 5 minutes)...")
    while True:
        schedule.run_pending()
        time.sleep(60)
