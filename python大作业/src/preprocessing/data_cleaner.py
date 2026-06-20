# 本文件作用：清洗原始评论数据，删除空内容、重复内容、网页噪声和跑题文本。
# 实现说明：使用正则清理文本，并通过主题相关词、长度阈值和中英文样本平衡控制最终有效数据质量。
import os
import re

import pandas as pd

from config import ANALYSIS_CONFIG


class DataCleaner:
    """Clean raw platform records and keep only effective comments."""

    def __init__(self):
        self.min_len = int(ANALYSIS_CONFIG.get("min_comment_length", 5))
        self.max_len = int(ANALYSIS_CONFIG.get("max_comment_length", 1000))
        self.boilerplate_patterns = [
            r"用微信扫码二维码",
            r"分享至好友和朋友圈",
            r"微信扫码二维码",
            r"扫码二维码",
            r"扫一扫",
            r"分享至",
            r"复制链接",
            r"打开微信",
        ]
        self.strong_topic_terms = {
            "zh": [
                "伊朗",
                "以色列",
                "美以",
                "美伊",
                "中东",
                "特朗普",
                "内塔尼亚胡",
                "哈梅内伊",
                "德黑兰",
                "真主党",
                "核设施",
                "美军基地",
            ],
            "en": [
                "iran",
                "israel",
                "netanyahu",
                "tehran",
                "hamenei",
                "hezbollah",
                "middle east",
                "idf",
                "iranian",
                "israeli",
            ],
        }
        self.weak_topic_terms = {
            "zh": ["美国", "战争", "冲突", "导弹", "空袭", "停火", "核", "美军"],
            "en": ["war", "conflict", "missile", "strike", "ceasefire", "nuclear", "trump", "america"],
        }
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        self.processed_data_dir = os.path.join(base_dir, "data", "processed")
        os.makedirs(self.processed_data_dir, exist_ok=True)

    def clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        print("Cleaning data...")
        if df.empty:
            return df

        required_columns = ["platform", "content", "publish_time", "user", "likes", "language"]
        for column in required_columns:
            if column not in df.columns:
                df[column] = "" if column != "likes" else 0

        initial_count = len(df)
        df = df.dropna(subset=["content"]).copy()
        df["cleaned_content"] = df["content"].apply(self.clean_text)
        df = df[df["cleaned_content"].str.len() > 0].copy()
        df = df.drop_duplicates(subset=["platform", "cleaned_content"]).copy()
        before_relevance = len(df)
        df = df[df.apply(self.is_relevant_comment, axis=1)].copy()
        removed_offtopic = before_relevance - len(df)
        if removed_offtopic:
            print(f"Relevance filter removed {removed_offtopic} off-topic rows")

        df = self.filter_by_length(df)
        df = self.balance_domestic_foreign(df)
        removed_count = initial_count - len(df)
        print(f"Cleaned rows: {len(df)} effective, {removed_count} removed")
        if "platform" in df.columns:
            print("Effective rows by platform:", df["platform"].value_counts().to_dict())
        return df

    def clean_text(self, text: str) -> str:
        if pd.isna(text):
            return ""

        text = str(text)
        for pattern in self.boilerplate_patterns:
            text = re.sub(pattern, " ", text)
        text = re.sub(r"https?://\S+|www\.\S+", " ", text)
        text = re.sub(r"<.*?>", " ", text)
        text = re.sub(r"@\w+", " ", text)
        text = re.sub(r"#", " ", text)
        text = re.sub(r"[^\w\s\u4e00-\u9fff.,!?;:'\"()\-\u2014]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def is_relevant_comment(self, row) -> bool:
        text = str(row.get("cleaned_content", ""))
        platform = str(row.get("platform", ""))
        if platform in {"youtube", "hackernews"}:
            text = " ".join(
                [
                    text,
                    str(row.get("keyword", "")),
                    str(row.get("video_title", "")),
                    str(row.get("story_title", "")),
                ]
            )
        language = str(row.get("language", "zh"))
        if language != "zh":
            lowered = text.lower()
            if any(term in lowered for term in self.strong_topic_terms["en"]):
                return True
            return sum(1 for term in self.weak_topic_terms["en"] if term in lowered) >= 2

        if any(term in text for term in self.strong_topic_terms["zh"]):
            return True
        return sum(1 for term in self.weak_topic_terms["zh"] if term in text) >= 2

    def filter_by_length(self, df: pd.DataFrame) -> pd.DataFrame:
        df["content_length"] = df["cleaned_content"].str.len()
        return df[
            (df["content_length"] >= self.min_len)
            & (df["content_length"] <= self.max_len)
        ].copy()

    def balance_domestic_foreign(self, df: pd.DataFrame) -> pd.DataFrame:
        if not ANALYSIS_CONFIG.get("balance_domestic_foreign", False) or df.empty:
            return df

        zh_df = df[df["language"] == "zh"].copy()
        foreign_df = df[df["language"] != "zh"].copy()
        if zh_df.empty or foreign_df.empty:
            return df

        random_state = int(ANALYSIS_CONFIG.get("balance_random_state", 2026))
        if len(foreign_df) > len(zh_df):
            foreign_df = foreign_df.sample(n=len(zh_df), random_state=random_state)
            balanced = pd.concat([zh_df, foreign_df], ignore_index=True)
        elif len(zh_df) > len(foreign_df):
            zh_df = zh_df.sample(n=len(foreign_df), random_state=random_state)
            balanced = pd.concat([zh_df, foreign_df], ignore_index=True)
        else:
            balanced = df

        print(
            "Balanced domestic/foreign rows:",
            {"zh": int((balanced["language"] == "zh").sum()), "foreign": int((balanced["language"] != "zh").sum())},
        )
        return balanced.sample(frac=1, random_state=random_state).reset_index(drop=True)

    def save_cleaned_data(self, df: pd.DataFrame, filename: str = "cleaned_comments.csv"):
        filepath = os.path.join(self.processed_data_dir, filename)
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        print(f"Cleaned data saved -> {filepath}")
        return filepath
