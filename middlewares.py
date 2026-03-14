from scrapy import signals
from scrapy.downloadermiddlewares.httpproxy import HttpProxyMiddleware
from scrapy.exceptions import IgnoreRequest

class TorProxyMiddleware(HttpProxyMiddleware):


    def process_request(self, request, spider):
        if ".onion" in request.url:
            spider.logger.info(f"requesting via Tor Proxy: {request.url}")
            request.meta["proxy"] = "socks5h://127.0.0.1:9050"

    def process_exception(self, request, exception, spider):

        spider.logger.error(f"Tor Proxy request fail: {request.url} | Error: {exception}")
        return None

class DarkwebCrawlerSpiderMiddleware:
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    def process_spider_input(self, response, spider):
        return None

    def process_spider_output(self, response, result, spider):
        for i in result:
            yield i

    def spider_opened(self, spider):
        spider.logger.info("Spider opened: %s" % spider.name)


class DarkwebCrawlerDownloaderMiddleware:

    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s

    def process_request(self, request, spider):
        return None

    def process_response(self, request, response, spider):
        return response

    def process_exception(self, request, exception, spider):
        return None

    def spider_opened(self, spider):
        spider.logger.info("Spider Downloader Middleware started: %s" % spider.name)
