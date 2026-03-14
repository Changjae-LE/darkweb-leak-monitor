import os
import json
import sqlite3
import time
import requests
import schedule
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import re

PROXIES = {
    "http": "socks5h://127.0.0.1:9050",
    "https": "socks5h://127.0.0.1:9050",
}

DB_FILE = "victim.db"

WHOIS_API_KEY = ""

def setup_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leaks (
            site TEXT NOT NULL,
            domain TEXT NOT NULL UNIQUE,
            upload_time TEXT DEFAULT NULL,
            country TEXT DEFAULT 'Unknown',
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    print("Database setup completed.")

def is_domain_in_db(domain):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM leaks WHERE domain = ?", (domain,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def get_domain_country(domain):
    try:
        api_url = f"https://www.whoisxmlapi.com/whoisserver/WhoisService?apiKey={WHOIS_API_KEY}&domainName={domain}&outputFormat=json"
        response = requests.get(api_url)
        data = response.json()

        if "WhoisRecord" in data and "registrant" in data["WhoisRecord"]:
            country = data["WhoisRecord"]["registrant"].get("country", "Unknown")
            return country
        return "Unknown"

    except Exception as e:
        print(f"WHOIS lookup failed ({domain}): {e}")
        return "Unknown"

def convert_date_format(date_str):
    match = re.match(r"(\d{2})/(\d{2})/(\d{4})", date_str)
    if match:
        day, month, year = match.groups()
        return f"{year}-{month}-{day}"
    return None

def crawl_leaks_with_selenium(target_url):

    options = Options()
    options.headless = True
    options.set_preference("network.proxy.type", 1)
    options.set_preference("network.proxy.socks", "127.0.0.1")
    options.set_preference("network.proxy.socks_port", 9050)
    options.set_preference("network.proxy.socks_remote_dns", True)

    driver = webdriver.Firefox(options=options)

    try:
        print(f"Connecting to {target_url}...")
        driver.get(target_url)

        WebDriverWait(driver, 90).until(
            EC.presence_of_element_located((By.CLASS_NAME, "cls_recordMiddle"))
        )
        time.sleep(10)

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(5)

        page_source = driver.page_source
        soup = BeautifulSoup(page_source, "html.parser")
        extracted_data = []

        records = soup.find_all("div", class_="cls_record")
        for record in records:
            domain_element = record.find("div", class_="cls_recordMiddle")
            action_date_element = None

            record_bottom = record.find("div", class_="cls_recordBottom")
            if record_bottom:
                date_labels = record_bottom.find_all("div", class_="cls_headerSmall")
                for label in date_labels:
                    if "Action date:" in label.get_text(strip=True):
                        action_date_element = label.find_next_sibling("div")
                        break

            if domain_element and action_date_element:
                domain_text = domain_element.get_text(strip=True)
                action_date_text = action_date_element.get_text(strip=True)
                action_date_text = convert_date_format(action_date_text)

                if domain_text.startswith("http") and "." in domain_text and action_date_text:
                    extracted_data.append((domain_text, action_date_text))

        return extracted_data

    except Exception as e:
        print(f"Selenium crawling error: {e}")
        return []

    finally:
        driver.quit()

def save_to_db(site, domain, upload_time):
    if is_domain_in_db(domain):
        return False

    country = get_domain_country(domain)

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO leaks (site, domain, upload_time, country) VALUES (?, ?, ?, ?)",
            (site, domain, upload_time, country)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def job():
    setup_database()
    target_url = "http://zohlm7ahjwegcedoz7lrdrti7bvpofymcayotp744qhx6gjmxbuo2yid.onion/"

    print(f"Crawling {target_url}...")
    extracted_data = crawl_leaks_with_selenium(target_url)

    if extracted_data:
        new_count = 0
        for domain, upload_time in extracted_data:
            if save_to_db(target_url, domain, upload_time):
                new_count += 1

        if new_count > 0:
            print(f"Crawl completed. {new_count} new domains stored.")
        else:
            print(f"Crawl completed. No new domains detected.")

job()

schedule.every(1).hours.do(job)

if __name__ == "__main__":
    print("Ransomware leak site monitoring started (runs every hour)...")
    while True:
        schedule.run_pending()
        time.sleep(60)