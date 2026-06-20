# 本文件作用：对清洗后的评论进行中英文分词，并去除停用词和无意义词。
# 实现说明：中文使用 Jieba，英文优先使用 NLTK，缺失时用正则提取英文单词作为兜底方案。
import re
from typing import List, Set

import jieba
import pandas as pd

try:
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize

    HAS_NLTK = True
except ImportError:
    HAS_NLTK = False
    stopwords = None
    word_tokenize = None


class TextTokenizer:
    """Chinese and English tokenizer with a no-nltk fallback."""

    def __init__(self):
        self.chinese_stopwords = self._load_chinese_stopwords()
        self.chinese_stopwords.update(
            {
                "分享",
                "微信",
                "好友",
                "朋友圈",
                "二维码",
                "扫码",
                "扫一扫",
                "复制",
                "链接",
                "客户端",
                "来源",
                "责任编辑",
            }
        )
        self.english_stopwords = self._load_english_stopwords()

    def _load_chinese_stopwords(self) -> Set[str]:
        return {
            "的",
            "了",
            "和",
            "是",
            "在",
            "我",
            "也",
            "有",
            "就",
            "都",
            "而",
            "及",
            "与",
            "着",
            "或",
            "一个",
            "没有",
            "我们",
            "他们",
            "这个",
            "那个",
        }

    def _load_english_stopwords(self) -> Set[str]:
        fallback = {
            "the",
            "a",
            "an",
            "and",
            "or",
            "but",
            "in",
            "on",
            "at",
            "to",
            "for",
            "of",
            "with",
            "by",
            "from",
            "as",
            "is",
            "was",
            "are",
            "were",
            "be",
            "this",
            "that",
            "it",
            "they",
            "their",
            "we",
            "our",
            "you",
            "your",
            "i",
            "me",
            "my",
        }
        if not HAS_NLTK:
            return fallback
        try:
            return set(stopwords.words("english"))
        except LookupError:
            return fallback

    def tokenize_chinese(self, text: str) -> List[str]:
        if not text or pd.isna(text):
            return []
        words = jieba.lcut(str(text))
        return [
            word.strip().lower()
            for word in words
            if word.strip() and len(word.strip()) > 1 and word not in self.chinese_stopwords
        ]

    def tokenize_english(self, text: str) -> List[str]:
        if not text or pd.isna(text):
            return []
        text = str(text).lower()
        try:
            words = word_tokenize(text) if HAS_NLTK else re.findall(r"[a-zA-Z]+", text)
        except LookupError:
            words = re.findall(r"[a-zA-Z]+", text)
        return [
            word
            for word in words
            if word.isalpha() and word not in self.english_stopwords and len(word) > 2
        ]

    def tokenize(self, text: str, language: str = "zh") -> List[str]:
        return self.tokenize_chinese(text) if language == "zh" else self.tokenize_english(text)

    def tokenize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        print("Tokenizing text...")
        df["tokens"] = df.apply(
            lambda row: self.tokenize(row["cleaned_content"], row.get("language", "zh")),
            axis=1,
        )
        return df
