# 本文件作用：采集网易公开搜索结果和文章段落，作为中文舆论文本来源。
# 实现说明：先按中文关键词搜索网易页面，再解析文章链接和正文段落，统一保存为评论记录格式。
import re
from typing import Dict, List
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from .base_crawler import BaseCrawler


class NeteaseCrawler(BaseCrawler):
    """Collect public NetEase search/article text as discussion records."""

    def __init__(self, config: Dict):
        super().__init__("netease", config)

    def crawl(self) -> List[Dict]:
        pages = int(self.config.get("pages", 10))
        seen_urls = set()
        for keyword in self.config.get("keywords", []):
            if self.should_stop() or self.too_many_failures():
                break
            for page in range(1, pages + 1):
                if self.should_stop() or self.too_many_failures():
                    break
                url = f"https://www.163.com/search?keyword={quote_plus(keyword)}&page={page}"
                response = self.get(url)
                if response is None:
                    continue
                article_urls = self._extract_article_urls(response.text)
                for article_url in article_urls:
                    if self.should_stop() or self.too_many_failures():
                        break
                    if article_url in seen_urls:
                        continue
                    seen_urls.add(article_url)
                    self._collect_article(article_url, keyword)
                    self.delay()
                self.delay()

        self.save_to_csv(self.comments)
        return self.comments

    def _extract_article_urls(self, html: str) -> List[str]:
        soup = BeautifulSoup(html, "html.parser")
        urls = []
        for link in soup.select("a[href]"):
            href = link.get("href", "")
            if "163.com" not in href:
                continue
            if "/article/" not in href and not re.search(r"/\d{2}/\d{4}/\d{2}/", href):
                continue
            if href.startswith("//"):
                href = "https:" + href
            urls.append(href)
        return list(dict.fromkeys(urls))[:20]

    def _collect_article(self, url: str, keyword: str):
        response = self.get(url)
        if response is None:
            return
        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.select_one("h1, .post_title, .article-title")
        title_text = title.get_text(" ", strip=True) if title else ""
        paragraphs = [
            self._clean_text(p.get_text(" ", strip=True))
            for p in soup.select("p")
        ]
        paragraphs = [p for p in paragraphs if len(p) >= 20]

        added = 0
        for paragraph in paragraphs[:12]:
            if self.should_stop():
                break
            content = " ".join(part for part in [title_text, paragraph] if part)
            if len(content) < 20:
                continue
            self.add_comment(
                content=content,
                user="netease_public",
                publish_time="",
                likes=0,
                language="zh",
                source_url=url,
                keyword=keyword,
                record_type="article_paragraph",
            )
            added += 1

        if added:
            return

        content = title_text
        if len(content) < 20:
            return
        self.add_comment(
            content=content,
            user="netease_public",
            publish_time="",
            likes=0,
            language="zh",
            source_url=url,
            keyword=keyword,
            record_type="article_title",
        )

    def _clean_text(self, text: str) -> str:
        return re.sub(r"\s+", " ", text or "").strip()
