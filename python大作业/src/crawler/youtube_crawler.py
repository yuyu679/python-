# 本文件作用：通过 YouTube Data API 采集英文视频评论，作为国外非中文平台数据来源。
# 实现说明：先搜索相关视频，再分页读取 commentThreads 接口中的顶层评论、作者、时间和点赞数。
from typing import Dict, List

from .base_crawler import BaseCrawler


class YouTubeCrawler(BaseCrawler):
    """Collect YouTube comments through the official Data API."""

    def __init__(self, config: Dict):
        super().__init__("youtube", config)
        self.api_key = config.get("api_key", "")

    def crawl(self) -> List[Dict]:
        if not self.api_key:
            print("[youtube] skipped: set youtube_api_key in cookies.local.json or YOUTUBE_API_KEY.")
            return []

        for keyword in self.config.get("keywords", []):
            if self.should_stop() or self.too_many_failures():
                break
            for video_id, video_title in self._search_videos(keyword):
                if self.should_stop() or self.too_many_failures():
                    break
                self._collect_comments(video_id, video_title, keyword)
                self.delay()

        self.save_to_csv(self.comments)
        return self.comments

    def _search_videos(self, keyword: str):
        url = "https://www.googleapis.com/youtube/v3/search"
        params = {
            "part": "snippet",
            "type": "video",
            "q": keyword,
            "maxResults": int(self.config.get("search_max_results", 25)),
            "order": "relevance",
            "key": self.api_key,
        }
        response = self.get(url, params=params)
        if response is None:
            return []
        videos = []
        for item in response.json().get("items", []):
            video_id = item.get("id", {}).get("videoId")
            title = item.get("snippet", {}).get("title", "")
            if video_id:
                videos.append((video_id, title))
        return videos

    def _collect_comments(self, video_id: str, video_title: str, keyword: str):
        page_token = None
        while not self.should_stop() and not self.too_many_failures():
            url = "https://www.googleapis.com/youtube/v3/commentThreads"
            params = {
                "part": "snippet",
                "videoId": video_id,
                "maxResults": int(self.config.get("comments_per_video", 100)),
                "textFormat": "plainText",
                "key": self.api_key,
            }
            if page_token:
                params["pageToken"] = page_token

            response = self.get(url, params=params)
            if response is None:
                break
            payload = response.json()
            for item in payload.get("items", []):
                snippet = item.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
                text = snippet.get("textDisplay", "")
                if not text:
                    continue
                self.add_comment(
                    content=text,
                    user=snippet.get("authorDisplayName", "anonymous"),
                    publish_time=snippet.get("publishedAt", ""),
                    likes=snippet.get("likeCount", 0),
                    language="en",
                    source_url=f"https://www.youtube.com/watch?v={video_id}",
                    keyword=keyword,
                    video_title=video_title,
                )
            page_token = payload.get("nextPageToken")
            if not page_token:
                break
            self.delay()
