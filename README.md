## Project Overview

This project is a monitoring system for ransomware leak sites hosted on the Tor network (.onion), commonly referred to as the Dark Web.
When a new leak is detected, users receive notifications via Slack, enabling rapid response to potential security threats.
A Flask-based web dashboard provides visualization of ransomware leak data, including the number of leaks by country and the most frequently affected domains.

## Features

- Crawling Dark Web ransomware leak sites
- Automatic victim domain collection
- WHOIS-based domain information lookup (OSINT)
- Slack-based security alerts
- Web dashboard for monitoring and visualization

## Tech Stack

Python, Scrapy, Selenium, Flask, Tor, SQLite, WHOIS, Slack API
