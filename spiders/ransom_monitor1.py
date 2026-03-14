import os
import time
import json
import requests
import sqlite3
import schedule
from bs4 import BeautifulSoup

PROXIES = {
    "http": "socks5h://127.0.0.1:9050",
    "https": "socks5h://127.0.0.1:9050",
}

DB_FILE = "victim.db"

CONFIG_FILE = "config.json"

WHOIS_API_KEY = ""
WHOIS_URL = "https://www.whoisxmlapi.com/whoisserver/WhoisService"

VALID_DOMAINS = (
    ".com", ".net", ".org", ".edu", ".za", ".ma", ".ca", ".vn", ".bank",
    ".in", ".th", ".uk", ".my", ".tr", ".br", ".sg", ".es", ".au", ".pl",
    ".cr", ".it", ".il", ".de", ".br"
)

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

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
    print("Database initialized.")

def is_domain_in_db(domain):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM leaks WHERE domain = ?", (domain,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def get_domain_country(domain):
    params = {
        "apiKey": WHOIS_API_KEY,
        "domainName": domain,
        "outputFormat": "json"
    }

    try:
        response = requests.get(WHOIS_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        return data.get("WhoisRecord", {}).get("registrant", {}).get("country", "Unknown")

    except requests.exceptions.RequestException as e:
        print(f"WHOIS request failed ({domain}): {e}")
        return "Unknown"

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

def authenticate(site):
    config = load_config()
    auth_config = config.get(site, {})

    session = requests.Session()
    if auth_config and auth_config.get("method") == "cookie":
        session.cookies.update(auth_config["cookies"])
    return session

def crawl_domains(target_url):
    site = target_url.replace("http://", "").replace("/", "")
    session = authenticate(site)

    try:
        response = session.get(target_url, proxies=PROXIES, timeout=30)

        if response.status_code == 401:
            print(f"Authentication failed for {target_url} (401 Unauthorized) - Cookie refresh required")
            return []

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        domains = []

        for card in soup.find_all("div", class_="col-12 col-md-6 col-lg-4"):
            anchor_tag = card.find("a", class_="index-anchor")

            if anchor_tag:
                domain_text = card.find("div", class_="card-title").text.strip()

                upload_time_div = card.find("div", class_="card-footer")
                upload_time = upload_time_div.text.strip() if upload_time_div else "N/A"

                if domain_text.endswith(VALID_DOMAINS):
                    domains.append((domain_text, upload_time))

        return domains

    except requests.exceptions.RequestException as e:
        print(f"Request failed ({target_url}): {e}")

    return []

def monitor_ransomware_sites():
    setup_database()

    targets = [
        "http://ransomxifxwc5eteopdobynonjctkxxvap77yqifu2emfbecgbqdw6qd.onion/",
    ]

    for target_url in targets:
        print(f"Crawling {target_url}...")
        domains = crawl_domains(target_url)
        
        if domains:
            new_count = 0
            for domain, upload_time in domains:
                if save_to_db(target_url, domain, upload_time):
                    new_count += 1

            if new_count > 0:
                print(f"Crawl completed. {new_count} new domains stored.")
            else:
                print(f"Crawl completed. No new domains detected.")

def job():
    monitor_ransomware_sites()

job()

schedule.every(1).hours.do(job)

if __name__ == "__main__":
    print("Ransomware victim site monitoring started (runs every hour)")
    while True:
        schedule.run_pending()
        time.sleep(60)
