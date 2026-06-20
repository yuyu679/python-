# 本文件作用：管理多个平台爬虫的运行，并把不同平台采集结果合并成统一数据表。
# 实现说明：根据 config.py 中启用的平台创建爬虫对象，读取历史 raw 数据，去重后输出 all_comments_combined.csv。
import os
from typing import Dict, Type

import pandas as pd

from config import CRAWLER_CONFIG

from .base_crawler import BaseCrawler
from .hackernews_crawler import HackerNewsCrawler
from .netease_crawler import NeteaseCrawler
from .youtube_crawler import YouTubeCrawler


class CrawlerManager:
    """Run enabled platform crawlers and merge their normalized records."""

    def __init__(self, config: Dict = None, enabled_platforms=None):
        self.config = config or CRAWLER_CONFIG
        self.enabled_platforms = set(enabled_platforms or [])
        self.crawlers: Dict[str, Type[BaseCrawler]] = {
            "netease": NeteaseCrawler,
            "youtube": YouTubeCrawler,
            "hackernews": HackerNewsCrawler,
        }
        self.all_comments = []

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        self.raw_data_dir = os.path.join(base_dir, "data", "raw")
        self.processed_data_dir = os.path.join(base_dir, "data", "processed")
        os.makedirs(self.raw_data_dir, exist_ok=True)
        os.makedirs(self.processed_data_dir, exist_ok=True)

    def run_all(self) -> pd.DataFrame:
        print("=" * 60)
        print("Starting real data collection")
        print("=" * 60)

        for platform, platform_config in self.config.items():
            if self.enabled_platforms and platform not in self.enabled_platforms:
                continue
            if not platform_config.get("enabled", False):
                print(f"[{platform}] disabled")
                continue
            if platform not in self.crawlers:
                print(f"[{platform}] no crawler implementation")
                continue

            print(f"\n[{platform}] collecting...")
            try:
                crawler = self.crawlers[platform](platform_config)
                comments = crawler.crawl()
                self.all_comments.extend(comments)
                print(f"[{platform}] collected {len(comments)} records")
            except KeyboardInterrupt:
                print("\nCollection interrupted by user; saving collected records so far.")
                break
            except Exception as exc:
                print(f"[{platform}] failed: {exc}")

        current_df = pd.DataFrame(self.all_comments)
        history_df = self._load_raw_history()
        frames = [frame for frame in [history_df, current_df] if frame is not None and not frame.empty]
        df = pd.concat(frames, ignore_index=True, sort=False) if frames else pd.DataFrame()
        if df.empty:
            print("No platform returned usable data.")
            return df
        df = self._deduplicate(df)

        output_path = os.path.join(self.processed_data_dir, "all_comments_combined.csv")
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        print(f"\nMerged {len(df)} rows -> {output_path}")
        print("By platform:", df["platform"].value_counts().to_dict())
        return df

    def _load_raw_history(self) -> pd.DataFrame:
        target_platforms = self._target_platforms()
        frames = []
        for filename in os.listdir(self.raw_data_dir):
            if not filename.endswith(".csv"):
                continue
            platform = filename.split("_", 1)[0]
            if target_platforms and platform not in target_platforms:
                continue
            path = os.path.join(self.raw_data_dir, filename)
            try:
                df = pd.read_csv(path)
            except Exception as exc:
                print(f"[history] skipped {filename}: {exc}")
                continue
            if df.empty or "platform" not in df.columns or "content" not in df.columns:
                continue
            frames.append(df)

        if not frames:
            return pd.DataFrame()
        df = pd.concat(frames, ignore_index=True, sort=False)
        df = self._deduplicate(df)
        print(f"[history] loaded {len(df)} existing raw records from data/raw")
        print("[history] by platform:", df["platform"].value_counts().to_dict())
        return df

    def load_raw_history(self) -> pd.DataFrame:
        return self._load_raw_history()

    def _target_platforms(self) -> set:
        if self.enabled_platforms:
            return set(self.enabled_platforms)
        return {
            platform
            for platform, platform_config in self.config.items()
            if platform_config.get("enabled", False)
        }

    def _deduplicate(self, df: pd.DataFrame) -> pd.DataFrame:
        columns = [column for column in ["platform", "content", "source_url"] if column in df.columns]
        if not columns:
            return df
        return df.drop_duplicates(subset=columns).copy()
