# 本文件作用：提取评论关键词，并根据规则把评论归纳为和平、战争、政治、经济、人道等主题。
# 实现说明：优先使用 TF-IDF 计算关键词权重，依赖不可用时退回词频统计；主题分类使用关键词命中规则。
from collections import Counter
from typing import Dict, List

import pandas as pd

try:
    from sklearn.feature_extraction.text import TfidfVectorizer

    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


class KeywordExtractor:
    """Keyword extraction and rule-based topic classification."""

    def extract_by_frequency(self, tokens_list: List[List[str]], top_k: int = 20) -> List[tuple]:
        all_tokens = []
        for tokens in tokens_list:
            all_tokens.extend(tokens)
        return Counter(all_tokens).most_common(top_k)

    def extract_by_tfidf(self, df: pd.DataFrame, top_k: int = 20) -> List[tuple]:
        if not HAS_SKLEARN or df.empty:
            return self.extract_by_frequency(df["tokens"].tolist(), top_k)

        texts = [" ".join(tokens) if isinstance(tokens, list) else "" for tokens in df["tokens"]]
        try:
            vectorizer = TfidfVectorizer(max_features=1000)
            matrix = vectorizer.fit_transform(texts)
            names = vectorizer.get_feature_names_out()
            scores = matrix.sum(axis=0).A1
            result = list(zip(names, scores))
            result.sort(key=lambda item: item[1], reverse=True)
            return [(word, round(float(score), 4)) for word, score in result[:top_k]]
        except Exception:
            return self.extract_by_frequency(df["tokens"].tolist(), top_k)

    def extract_keywords(self, df: pd.DataFrame, method: str = "tfidf", top_k: int = 20) -> Dict:
        print("Extracting keywords...")
        extractor = self.extract_by_tfidf if method == "tfidf" else self.extract_by_frequency
        results = {"overall": [], "by_platform": {}, "by_language": {}}

        results["overall"] = extractor(df, top_k) if method == "tfidf" else extractor(df["tokens"].tolist(), top_k)

        for platform in df["platform"].unique():
            platform_df = df[df["platform"] == platform]
            results["by_platform"][platform] = (
                extractor(platform_df, top_k)
                if method == "tfidf"
                else extractor(platform_df["tokens"].tolist(), top_k)
            )

        for lang in df["language"].unique():
            lang_df = df[df["language"] == lang]
            results["by_language"][lang] = (
                extractor(lang_df, top_k)
                if method == "tfidf"
                else extractor(lang_df["tokens"].tolist(), top_k)
            )

        return results

    def classify_comment(self, text: str) -> str:
        categories = {
            "peace": ["peace", "diplomacy", "ceasefire", "和平", "停火", "谈判", "外交"],
            "war": ["war", "conflict", "attack", "violence", "战争", "冲突", "袭击", "军事"],
            "politics": ["government", "policy", "country", "un", "us", "china", "政府", "国家", "联合国", "美国"],
            "economy": ["economy", "oil", "market", "price", "energy", "经济", "石油", "市场", "能源", "价格"],
            "humanitarian": ["humanitarian", "civilian", "refugee", "aid", "victim", "平民", "难民", "援助", "伤亡"],
        }
        lowered = text.lower()
        scores = {
            category: sum(1 for keyword in keywords if keyword in lowered)
            for category, keywords in categories.items()
        }
        best_category, best_score = max(scores.items(), key=lambda item: item[1])
        return best_category if best_score > 0 else "other"

    def classify_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        print("Classifying topics...")
        df["category"] = df["cleaned_content"].apply(self.classify_comment)
        print("Topic counts:", df["category"].value_counts().to_dict())
        return df
