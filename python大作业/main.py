#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 本文件作用：项目主入口，负责串联数据采集、清洗、分词、情感分析、关键词提取和可视化输出。
# 实现说明：使用 CommentAnalysisPipeline 封装完整流程，并通过命令行参数选择使用历史数据、指定 CSV 或重新采集。
import argparse
import json
import os
import sys
from datetime import datetime

base_dir = os.path.dirname(__file__)
deps_run_path = os.path.join(base_dir, ".deps_run")
legacy_deps_path = os.path.join(base_dir, ".deps")
deps_paths = [deps_run_path, legacy_deps_path] if os.getenv("USE_LOCAL_DEPS") == "1" else []
src_path = os.path.join(os.path.dirname(__file__), "src")
if src_path not in sys.path:
    sys.path.insert(0, src_path)

import pandas as pd

sys.modules.setdefault("simplejson", None)
sys.modules.setdefault("socks", None)

from config import ANALYSIS_CONFIG
from src.crawler.crawler_manager import CrawlerManager
from src.preprocessing.data_cleaner import DataCleaner
from src.preprocessing.tokenizer import TextTokenizer

if sys.modules.get("simplejson") is None:
    sys.modules.pop("simplejson", None)

for deps_path in deps_paths:
    if os.path.isdir(deps_path) and deps_path not in sys.path:
        sys.path.append(deps_path)

from src.analysis.keyword_extractor import KeywordExtractor
from src.analysis.sentiment_analyzer import SentimentAnalyzer
from src.visualization.visualizer import DataVisualizer


class CommentAnalysisPipeline:
    """End-to-end pipeline for direction 2 of the course assignment."""

    def __init__(self, platforms=None):
        self.crawler_manager = CrawlerManager(enabled_platforms=platforms)
        self.data_cleaner = DataCleaner()
        self.tokenizer = TextTokenizer()
        self.sentiment_analyzer = SentimentAnalyzer()
        self.keyword_extractor = KeywordExtractor()
        self.visualizer = DataVisualizer()

        self.base_dir = os.path.dirname(__file__)
        self.processed_data_dir = os.path.join(self.base_dir, "data", "processed")
        self.output_dir = os.path.join(self.base_dir, "output")
        os.makedirs(self.processed_data_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

    def run(self, use_existing_data: bool = False, input_csv: str = None, use_raw_history: bool = False):
        print("=" * 60)
        print("Global comment analysis and visualization")
        print("=" * 60)

        if input_csv:
            df = self._load_csv(input_csv)
        elif use_raw_history:
            df = self.crawler_manager.load_raw_history()
        elif use_existing_data:
            df = self._load_existing_data(allow_collect=False)
        else:
            df = self.crawler_manager.run_all()
        if df is None or df.empty:
            print("No data available. Use real crawling, --input-csv, or put verified data in data/processed.")
            return

        df = self.data_cleaner.clean_dataframe(df)
        if df.empty:
            print("No effective comments after cleaning.")
            return

        quality_report = self._build_quality_report(df)
        self._print_quality_report(quality_report)

        df = self.tokenizer.tokenize_dataframe(df)
        df = self.sentiment_analyzer.analyze_dataframe(df)
        sentiment_summary = self.sentiment_analyzer.get_sentiment_summary(df)

        df = self.keyword_extractor.classify_dataframe(df)
        keywords_result = self.keyword_extractor.extract_keywords(df)

        final_data_path = os.path.join(self.processed_data_dir, "final_analysis_data.csv")
        df.to_csv(final_data_path, index=False, encoding="utf-8-sig")
        print(f"Final analysis data saved -> {final_data_path}")

        conclusions = self._build_conclusions(df, sentiment_summary, keywords_result, quality_report)
        summary_path = self._save_summary(sentiment_summary, keywords_result, quality_report, conclusions)

        self.visualizer.generate_all_charts(df, sentiment_summary, keywords_result)
        self._print_conclusions(conclusions)
        print(f"Analysis summary saved -> {summary_path}")

    def _load_existing_data(self, allow_collect: bool = True) -> pd.DataFrame:
        candidates = [
            os.path.join(self.processed_data_dir, "all_comments_combined.csv"),
            os.path.join(self.processed_data_dir, "final_analysis_data.csv"),
        ]
        for path in candidates:
            if os.path.exists(path):
                print(f"Loading existing data -> {path}")
                return pd.read_csv(path)
        if allow_collect:
            print("Existing data not found; collecting new data.")
            return self.crawler_manager.run_all()
        return pd.DataFrame()

    def _load_csv(self, path: str) -> pd.DataFrame:
        if not os.path.exists(path):
            print(f"Input CSV not found: {path}")
            return pd.DataFrame()
        print(f"Loading input CSV -> {path}")
        return pd.read_csv(path)

    def _build_quality_report(self, df: pd.DataFrame) -> dict:
        min_effective = int(ANALYSIS_CONFIG.get("min_effective_comments", 3000))
        platform_counts = df["platform"].value_counts().to_dict()
        foreign_non_zh = df[df["language"] != "zh"]["platform"].nunique()
        return {
            "effective_comments": int(len(df)),
            "required_effective_comments": min_effective,
            "meets_comment_count": len(df) >= min_effective,
            "platform_count": int(df["platform"].nunique()),
            "meets_platform_count": df["platform"].nunique() >= 3,
            "foreign_non_chinese_platform_count": int(foreign_non_zh),
            "meets_foreign_platform": foreign_non_zh >= 1,
            "platform_counts": {str(k): int(v) for k, v in platform_counts.items()},
        }

    def _print_quality_report(self, report: dict):
        print("\nDirection 2 quality check")
        print(f"- effective comments: {report['effective_comments']} / {report['required_effective_comments']}")
        print(f"- platform count: {report['platform_count']} / 3")
        print(f"- foreign non-Chinese platforms: {report['foreign_non_chinese_platform_count']} / 1")
        print(f"- by platform: {report['platform_counts']}")
        if not report["meets_comment_count"]:
            print("WARNING: effective comments are below 3000; collect more data before final submission.")

    def _save_summary(self, sentiment_summary, keywords_result, quality_report, conclusions) -> str:
        def serializable(value):
            try:
                import numpy as np

                if isinstance(value, np.integer):
                    return int(value)
                if isinstance(value, np.floating):
                    return float(value)
                if isinstance(value, np.ndarray):
                    return value.tolist()
            except Exception:
                pass
            return value

        summary = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "quality_report": quality_report,
            "sentiment_summary": sentiment_summary,
            "keywords_summary": {
                "overall_top20": keywords_result["overall"][:20],
                "by_platform": {k: v[:15] for k, v in keywords_result["by_platform"].items()},
                "by_language": {k: v[:15] for k, v in keywords_result["by_language"].items()},
            },
            "conclusions": conclusions,
        }
        path = os.path.join(self.output_dir, "analysis_summary.json")
        with open(path, "w", encoding="utf-8") as file:
            json.dump(summary, file, ensure_ascii=False, indent=2, default=serializable)
        return path

    def _build_conclusions(self, df, sentiment_summary, keywords_result, quality_report) -> list:
        conclusions = []
        total = sentiment_summary["total"]
        if total:
            dominant = max(
                ["positive", "negative", "neutral"],
                key=lambda key: sentiment_summary[f"{key}_count"],
            )
            conclusions.append(
                f"Overall public sentiment is mainly {dominant}, accounting for "
                f"{sentiment_summary[f'{dominant}_percent']}% of effective comments."
            )

        platform_counts = quality_report["platform_counts"]
        if platform_counts:
            largest_platform = max(platform_counts, key=platform_counts.get)
            conclusions.append(
                f"The largest data source is {largest_platform}, with {platform_counts[largest_platform]} effective comments."
            )

        top_keywords = [word for word, _ in keywords_result["overall"][:5]]
        if top_keywords:
            conclusions.append(
                "High-frequency discussion terms include: " + ", ".join(map(str, top_keywords)) + "."
            )

        category_counts = df["category"].value_counts().to_dict()
        if category_counts:
            largest_category = max(category_counts, key=category_counts.get)
            conclusions.append(
                f"The most common topic category is {largest_category}, indicating the main discussion focus."
            )

        if not quality_report["meets_comment_count"]:
            conclusions.append(
                "The current dataset is not yet submission-ready because it has fewer than 3000 effective comments."
            )
        return conclusions

    def _print_conclusions(self, conclusions):
        print("\nMeaningful conclusions")
        for index, conclusion in enumerate(conclusions, 1):
            print(f"{index}. {conclusion}")


def main():
    parser = argparse.ArgumentParser(description="Direction 2 global comment analysis")
    parser.add_argument("--use-existing", action="store_true", help="Use existing CSV data instead of crawling")
    parser.add_argument("--use-raw-history", action="store_true", help="Analyze all historical raw CSV files")
    parser.add_argument("--input-csv", help="Analyze a verified CSV file instead of crawling")
    parser.add_argument(
        "--platforms",
        nargs="+",
        choices=[
            "netease",
            "youtube",
            "hackernews",
        ],
        help="Only crawl selected platforms, for example: --platforms netease youtube hackernews",
    )
    args = parser.parse_args()

    pipeline = CommentAnalysisPipeline(platforms=args.platforms)
    pipeline.run(
        use_existing_data=args.use_existing,
        input_csv=args.input_csv,
        use_raw_history=args.use_raw_history,
    )


if __name__ == "__main__":
    main()
