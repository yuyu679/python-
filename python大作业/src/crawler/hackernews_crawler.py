# 本文件作用：通过 Hacker News Algolia 公共接口采集英文评论，补充国外技术社区讨论数据。
# 实现说明：按英文关键词搜索 comment 类型记录，清理 HTML 标签后保存为统一评论格式。
import html
import re
from typing import Dict, List

from .base_crawler import BaseCrawler


class HackerNewsCrawler(BaseCrawler):
    """Collect public Hacker News comments through the Algolia API."""

    def __init__(self, config: Dict):
        super().__init__("hackernews", config)

    def crawl(self) -> List[Dict]:
        pages = int(self.config.get("pages", 5))
        seen_ids = set()
        for keyword in self.config.get("keywords", []):
            if self.should_stop() or self.too_many_failures():
                break
            for page in range(pages):
                if self.should_stop() or self.too_many_failures():
                    break
                response = self.get(
                    "https://hn.algolia.com/api/v1/search_by_date",
                    params={
                        "query": keyword,
                        "tags": "comment",
                        "hitsPerPage": int(self.config.get("hits_per_page", 100)),
                        "page": page,
                    },
                )
                if response is None:
                    continue
                try:
                    payload = response.json()
                except ValueError:
                    self.failure_count += 1
                    print("[hackernews] api returned non-json response")
                    continue

                hits = payload.get("hits", [])
                if not hits:
                    break
                for item in hits:
                    if self.should_stop():
                        break
                    object_id = item.get("objectID")
                    if object_id in seen_ids:
                        continue
                    seen_ids.add(object_id)
                    content = self._clean_html(item.get("comment_text", ""))
                    if len(content) < 5:
                        continue
                    self.add_comment(
                        content=content,
                        user=item.get("author", "hn_user"),
                        publish_time=item.get("created_at", ""),
                        likes=item.get("points") or 0,
                        language="en",
                        source_url=item.get("story_url") or f"https://news.ycombinator.com/item?id={object_id}",
                        keyword=keyword,
                        story_title=item.get("story_title", ""),
                    )
                self.delay()

        self.save_to_csv(self.comments)
        return self.comments

    def _clean_html(self, text: str) -> str:
        text = html.unescape(text or "")
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
