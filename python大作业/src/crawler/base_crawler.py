# 本文件作用：定义所有平台爬虫共用的基础类，统一请求、延迟、失败处理和 CSV 保存逻辑。
# 实现说明：各平台爬虫继承 BaseCrawler，只需要实现自己的 crawl() 采集方法即可。
import os
import random
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd
import requests


class BaseCrawler(ABC):
    """Base class for real web/API comment collectors."""

    def __init__(self, platform_name: str, config: Dict):
        self.platform_name = platform_name
        self.config = config
        self.comments: List[Dict] = []
        self.failure_count = 0
        self.max_failures = int(config.get("max_failures", 5))
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": config.get(
                    "user_agent",
                    (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    ),
                ),
                "Accept-Language": config.get("accept_language", "zh-CN,zh;q=0.9,en;q=0.8"),
            }
        )

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        self.raw_data_dir = os.path.join(base_dir, "data", "raw")
        os.makedirs(self.raw_data_dir, exist_ok=True)

    @abstractmethod
    def crawl(self) -> List[Dict]:
        """Collect comments/posts and return normalized dictionaries."""

    def get(self, url: str, **kwargs) -> Optional[requests.Response]:
        timeout = kwargs.pop(
            "timeout",
            (
                float(self.config.get("connect_timeout", 5)),
                float(self.config.get("read_timeout", self.config.get("timeout", 10))),
            ),
        )
        try:
            response = self.session.get(url, timeout=timeout, **kwargs)
            if response.status_code == 200:
                return response
            self.failure_count += 1
            if response.status_code in {401, 403}:
                self.failure_count = self.max_failures
            print(f"[{self.platform_name}] request failed: {response.status_code} {url}")
        except requests.RequestException as exc:
            self.failure_count += 1
            print(f"[{self.platform_name}] request error: {exc}")
        return None

    def add_comment(
        self,
        content: str,
        user: Optional[str] = None,
        publish_time: Optional[str] = None,
        likes: int = 0,
        language: Optional[str] = None,
        source_url: Optional[str] = None,
        **kwargs,
    ):
        content = (content or "").strip()
        if not content:
            return

        comment = {
            "platform": self.platform_name,
            "content": content,
            "user": user or "unknown",
            "publish_time": publish_time or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "likes": int(likes or 0),
            "language": language or ("zh" if self.platform_name == "netease" else "en"),
            "source_url": source_url,
            **kwargs,
        }
        self.comments.append(comment)

    def should_stop(self) -> bool:
        return len(self.comments) >= int(self.config.get("max_comments", 1000))

    def too_many_failures(self) -> bool:
        if self.failure_count >= self.max_failures:
            print(f"[{self.platform_name}] skipped after {self.failure_count} failed requests.")
            return True
        return False

    def delay(self):
        base_delay = float(self.config.get("request_delay", 2))
        jitter = random.uniform(0, float(self.config.get("request_jitter", 1)))
        time.sleep(base_delay + jitter)

    def save_to_csv(self, data: List[Dict], filename: Optional[str] = None):
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.platform_name}_{timestamp}.csv"

        filepath = os.path.join(self.raw_data_dir, filename)
        if not data:
            print(f"[{self.platform_name}] no data to save")
            return None

        df = pd.DataFrame(data)
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        print(f"[{self.platform_name}] saved {len(df)} rows -> {filepath}")
        return filepath
