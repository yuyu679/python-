# 本文件作用：对中文和英文评论进行情感分析，输出情感分数和正面/负面/中性标签。
# 实现说明：中文优先使用 SnowNLP，英文优先使用 TextBlob，再用 0.6 和 0.4 阈值划分情感类别。
from typing import Dict, Tuple

import pandas as pd

from config import ANALYSIS_CONFIG

try:
    from snownlp import SnowNLP
except ImportError:
    SnowNLP = None

try:
    from textblob import TextBlob
except ImportError:
    TextBlob = None


class SentimentAnalyzer:
    """Sentiment analysis for Chinese and English comments."""

    def __init__(self):
        self.threshold_pos = float(ANALYSIS_CONFIG.get("sentiment_threshold_positive", 0.6))
        self.threshold_neg = float(ANALYSIS_CONFIG.get("sentiment_threshold_negative", 0.4))

    def analyze_chinese(self, text: str) -> Tuple[float, str]:
        if SnowNLP is None:
            score = self._lexicon_score(text, positive=["和平", "支持", "希望", "理性"], negative=["战争", "伤亡", "反对", "危机"])
        else:
            try:
                score = SnowNLP(text).sentiments
            except Exception:
                score = 0.5
        return score, self._classify_sentiment(score)

    def analyze_english(self, text: str) -> Tuple[float, str]:
        if TextBlob is None:
            score = self._lexicon_score(
                text.lower(),
                positive=["peace", "hope", "support", "safe", "diplomacy"],
                negative=["war", "violence", "crisis", "dead", "suffering"],
            )
        else:
            try:
                polarity = TextBlob(text).sentiment.polarity
                score = (polarity + 1) / 2
            except Exception:
                score = 0.5
        return score, self._classify_sentiment(score)

    def _classify_sentiment(self, score: float) -> str:
        if score >= self.threshold_pos:
            return "positive"
        if score <= self.threshold_neg:
            return "negative"
        return "neutral"

    @staticmethod
    def _lexicon_score(text: str, positive, negative) -> float:
        pos_hits = sum(1 for word in positive if word in text)
        neg_hits = sum(1 for word in negative if word in text)
        if pos_hits == neg_hits:
            return 0.5
        return 0.5 + max(min((pos_hits - neg_hits) * 0.15, 0.45), -0.45)

    def analyze(self, text: str, language: str = "zh") -> Tuple[float, str]:
        return self.analyze_chinese(text) if language == "zh" else self.analyze_english(text)

    def analyze_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        print("Analyzing sentiment...")
        results = df.apply(
            lambda row: self.analyze(row["cleaned_content"], row.get("language", "zh")),
            axis=1,
        )
        df["sentiment_score"] = [r[0] for r in results]
        df["sentiment"] = [r[1] for r in results]
        print("Sentiment counts:", df["sentiment"].value_counts().to_dict())
        return df

    def get_sentiment_summary(self, df: pd.DataFrame) -> Dict:
        summary = {}
        total = len(df)
        sentiment_counts = df["sentiment"].value_counts()
        summary["total"] = total

        for sent in ["positive", "negative", "neutral"]:
            count = int(sentiment_counts.get(sent, 0))
            summary[f"{sent}_count"] = count
            summary[f"{sent}_percent"] = round(count / total * 100, 2) if total else 0

        summary["by_platform"] = {}
        for platform in df["platform"].unique():
            platform_df = df[df["platform"] == platform]
            platform_counts = platform_df["sentiment"].value_counts()
            summary["by_platform"][platform] = {
                "total": int(len(platform_df)),
                "positive": int(platform_counts.get("positive", 0)),
                "negative": int(platform_counts.get("negative", 0)),
                "neutral": int(platform_counts.get("neutral", 0)),
            }

        return summary
