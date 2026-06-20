# 本文件作用：集中保存项目路径、搜索关键词、爬虫平台配置和分析参数。
# 实现说明：程序启动时会读取这里的 CRAWLER_CONFIG 和 ANALYSIS_CONFIG，避免把平台参数分散写在各个模块里。
import os
import json
from pathlib import Path


BASE_DIR = Path(__file__).parent

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

OUTPUT_DIR = BASE_DIR / "output"
VISUALIZATION_DIR = OUTPUT_DIR / "visualization"

for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, OUTPUT_DIR, VISUALIZATION_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


def _load_local_cookies() -> dict:
    cookie_file = BASE_DIR / "cookies.local.json"
    if not cookie_file.exists():
        return {}
    try:
        with cookie_file.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        print(f"Failed to read cookies.local.json: {exc}")
        return {}


LOCAL_COOKIES = _load_local_cookies()


PROJECT_KEYWORDS_ZH = [
    "美以伊战争",
    "伊朗反击美以",
    "美以伊战争中国网友看法",
    "中东冲突",
    "以色列 伊朗 美国",
    "以色列袭击伊朗",
    "美国轰炸伊朗",
    "伊朗反击以色列",
    "美军 伊朗 核设施",
    "特朗普 伊朗 以色列",
    "中东战争 伊朗 以色列",
]

PROJECT_KEYWORDS_EN = [
    "Israel Iran war",
    "US Iran tensions",
    "Middle East conflict",
    "Iran Israel conflict",
]


CRAWLER_CONFIG = {
    "netease": {
        "enabled": True,
        "keywords": PROJECT_KEYWORDS_ZH,
        "max_comments": 1800,
        "pages": 100,
        "request_delay": 1.5,
        "connect_timeout": 4,
        "read_timeout": 8,
        "max_failures": 4,
    },
    "youtube": {
        "enabled": bool(os.getenv("YOUTUBE_API_KEY", LOCAL_COOKIES.get("youtube_api_key", ""))),
        "keywords": PROJECT_KEYWORDS_EN,
        "max_comments": 2500,
        "search_max_results": 50,
        "comments_per_video": 100,
        "request_delay": 0.5,
        "connect_timeout": 4,
        "read_timeout": 10,
        "max_failures": 4,
        "api_key": os.getenv("YOUTUBE_API_KEY", LOCAL_COOKIES.get("youtube_api_key", "")),
    },
    "hackernews": {
        "enabled": True,
        "keywords": PROJECT_KEYWORDS_EN,
        "max_comments": 800,
        "pages": 10,
        "hits_per_page": 100,
        "request_delay": 0.8,
        "connect_timeout": 4,
        "read_timeout": 10,
        "max_failures": 4,
    },
}


ANALYSIS_CONFIG = {
    "min_comment_length": 5,
    "max_comment_length": 1000,
    "sentiment_threshold_positive": 0.6,
    "sentiment_threshold_negative": 0.4,
    "min_effective_comments": 3000,
    "balance_domestic_foreign": True,
    "balance_random_state": 2026,
}
