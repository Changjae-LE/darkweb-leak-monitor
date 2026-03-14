import os
import time
import json
import sqlite3
import threading
import datetime
import requests
from flask import Flask, render_template, request, jsonify
from collections import Counter
from tldextract import extract
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

app = Flask(__name__)
DB_FILE = "victim.db"
KNOWN_DOMAINS_FILE = "known_domains.json"

# Slack Setting
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_CHANNEL_ID = "C08EJCTPT9V" # Channel ID
SLACK_WEBHOOK_URL = ""
slack_client = WebClient(token=SLACK_BOT_TOKEN)

NEW_BADGE_HOURS = 24

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def load_known_domains():
    if os.path.exists(KNOWN_DOMAINS_FILE):
        with open(KNOWN_DOMAINS_FILE, "r", encoding="utf-8") as f:
            try:
                return set(json.load(f))
            except json.JSONDecodeError:
                return set()
    return set()

def save_known_domains(domains):
    with open(KNOWN_DOMAINS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(domains), f, indent=4)

def get_domain_tld(domain):
    extracted = extract(domain)
    return extracted.suffix if extracted.suffix else "Unknown"

@app.route('/')
def index():
    return render_template("index.html")

@app.route('/visualization')
def visualization():
    return render_template("visualization.html")

@app.route('/api/domains', methods=['GET'])
def get_domains():
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 20))
    offset = (page - 1) * limit
    search_query = request.args.get("search", "").strip()
    date_filter = request.args.get("date", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor()
    query = "SELECT domain, upload_time, timestamp FROM leaks WHERE 1=1"
    params = []

    if search_query:
        query += " AND domain = ?"
        params.append(search_query)

    if date_filter:
        query += " AND DATE(upload_time) >= ?"
        params.append(date_filter)

    count_query = "SELECT COUNT(*) FROM (" + query + ")"
    cursor.execute(count_query, params)
    total_rows = cursor.fetchone()[0]
    total_pages = (total_rows // limit) + (1 if total_rows % limit > 0 else 0)

    query += " ORDER BY upload_time DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    cursor.execute(query, params)
    results = cursor.fetchall()
    conn.close()

    now = datetime.datetime.now()
    data = []
    for row in results:
        timestamp = datetime.datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S")
        is_new = (now - timestamp).total_seconds() / 3600 < NEW_BADGE_HOURS
        row_dict = dict(row)
        row_dict["is_new"] = is_new
        data.append(row_dict)

    return jsonify({"domains": data, "total_pages": total_pages})

@app.route('/api/tld_stats', methods=['GET'])
def get_tld_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT domain FROM leaks")
    results = cursor.fetchall()
    conn.close()
    
    tld_list = [get_domain_tld(row["domain"]) for row in results]
    tld_counts = dict(Counter(tld_list))
    
    return jsonify(tld_counts)

def watch_db_updates():
    known_domains = load_known_domains()

    while True:
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT domain FROM leaks ORDER BY timestamp DESC LIMIT 50")
            latest_domains = {row["domain"] for row in cursor.fetchall()}
            conn.close()

            new_domains = latest_domains - known_domains

            if new_domains:
                print(f"New Domain Detected: {new_domains}")
                send_slack_alert(list(new_domains))
                known_domains.update(new_domains)
                save_known_domains(known_domains)

        except Exception as e:
            print(f"DB Error: {e}")

        time.sleep(60)

def send_slack_alert(new_domains):
    if not new_domains:
        print("No new domains detected. Slack alert will not be sent.")
        return

    message = (
        ":rotating_light: *New Ransomware Victim Site Detected!* :rotating_light:\n\n"
        "*Threat Intelligence Alert*\n\n"
        "*Affected Domains:*\n"
    )

    message += "\n".join([f"🔴 `{domain}`" for domain in new_domains[:20]])

    payload = {"text": message}

    try:
        response = requests.post(SLACK_WEBHOOK_URL, data=json.dumps(payload), headers={"Content-Type": "application/json"})
        if response.status_code == 200:
            print("Slack alert sent successfully")
        else:
            print(f"Slack alert failed: {response.status_code}, response: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"Slack alert error: {e}")

if __name__ == '__main__':
    threading.Thread(target=watch_db_updates, daemon=True).start()
    app.run(debug=True, host='0.0.0.0', port=5000)
