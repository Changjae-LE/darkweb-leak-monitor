# Scrapy settings for darkweb_crawler project

BOT_NAME = "darkweb_crawler"
SPIDER_MODULES = ["darkweb_crawler.spiders"]
NEWSPIDER_MODULE = "darkweb_crawler.spiders"

HTTPPROXY_ENABLED = True
PROXY_URL = "socks5h://127.0.0.1:9050"

PROXY_URL = "socks5h://127.0.0.1:9050"

DOWNLOADER_MIDDLEWARES = {
    'scrapy.downloadermiddlewares.httpproxy.HttpProxyMiddleware': 750,
}
import os
os.environ["http_proxy"] = "socks5h://127.0.0.1:9050"
os.environ["https_proxy"] = "socks5h://127.0.0.1:9050"

HTTPPROXY_ENABLED = True
REQUESTS_PROXY = PROXY_URL


USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
DOWNLOAD_DELAY = 3
RETRY_ENABLED = True
RETRY_TIMES = 15 
RETRY_HTTP_CODES = [500, 502, 503, 504, 403, 408]
DOWNLOAD_TIMEOUT = 180
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
ROBOTSTXT_OBEY = False

DEFAULT_REQUEST_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
}

CONCURRENT_REQUESTS = 8
CONCURRENT_REQUESTS_PER_DOMAIN = 4
CONCURRENT_REQUESTS_PER_IP = 4

HTTPCACHE_ENABLED = False

FEED_EXPORT_ENCODING = "utf-8"
