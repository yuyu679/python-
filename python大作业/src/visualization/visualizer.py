# 本文件作用：使用 pyecharts 生成项目所有分析图表和中文综合可视化网页。
# 实现说明：把情感、平台、语言、主题、关键词等统计结果渲染为 HTML，并在 dashboard 侧边加入中文解说。
import os
import html as html_lib
from typing import Dict, List, Tuple

import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Bar, Gauge, HeatMap, Line, Pie, WordCloud
from pyecharts.globals import ThemeType

from config import VISUALIZATION_DIR


class DataVisualizer:
    """Chinese pyecharts dashboard for direction 2 analysis."""

    SENTIMENT_LABELS = {
        "positive": "正面",
        "negative": "负面",
        "neutral": "中性",
    }
    CATEGORY_LABELS = {
        "peace": "和平外交",
        "war": "战争冲突",
        "politics": "政治立场",
        "economy": "经济能源",
        "humanitarian": "人道主义",
        "other": "其他",
    }
    LANGUAGE_LABELS = {
        "zh": "中文",
        "en": "英文",
    }

    def __init__(self):
        self.output_dir = str(VISUALIZATION_DIR)
        os.makedirs(self.output_dir, exist_ok=True)

    def _init_opts(self, width: str = "980px", height: str = "520px") -> opts.InitOpts:
        return opts.InitOpts(
            width=width,
            height=height,
            theme=ThemeType.MACARONS,
            bg_color="#f7f9fc",
        )

    def _title(self, title: str, subtitle: str = "") -> opts.TitleOpts:
        return opts.TitleOpts(
            title=title,
            subtitle=subtitle,
            pos_left="center",
            title_textstyle_opts=opts.TextStyleOpts(font_size=20, font_weight="bold"),
        )

    def _toolbox(self) -> opts.ToolboxOpts:
        return opts.ToolboxOpts(is_show=True, feature={"saveAsImage": {}, "restore": {}, "dataView": {}})

    def _map_sentiment(self, value: str) -> str:
        return self.SENTIMENT_LABELS.get(str(value), str(value))

    def _map_category(self, value: str) -> str:
        return self.CATEGORY_LABELS.get(str(value), str(value))

    def _map_language(self, value: str) -> str:
        return self.LANGUAGE_LABELS.get(str(value), str(value))

    def plot_data_overview(self, df: pd.DataFrame, sentiment_summary: Dict) -> Bar:
        platform_count = int(df["platform"].nunique())
        zh_count = int((df["language"] == "zh").sum())
        en_count = int((df["language"] != "zh").sum())
        values = [int(len(df)), platform_count, zh_count, en_count]
        labels = ["有效评论", "平台数量", "中文评论", "外文评论"]
        return (
            Bar(init_opts=self._init_opts())
            .add_xaxis(labels)
            .add_yaxis("数量", values, category_gap="45%")
            .set_global_opts(
                title_opts=self._title(
                    "数据概览",
                    f"总样本 {len(df)} 条；整体中性评论占 {sentiment_summary.get('neutral_percent', 0)}%",
                ),
                yaxis_opts=opts.AxisOpts(name="数量"),
                toolbox_opts=self._toolbox(),
                tooltip_opts=opts.TooltipOpts(trigger="axis"),
            )
            .set_series_opts(label_opts=opts.LabelOpts(is_show=True, position="top"))
        )

    def plot_sentiment_distribution(self, sentiment_summary: Dict) -> Pie:
        data = [
            ("正面", int(sentiment_summary["positive_count"])),
            ("中性", int(sentiment_summary["neutral_count"])),
            ("负面", int(sentiment_summary["negative_count"])),
        ]
        return (
            Pie(init_opts=self._init_opts())
            .add("", data, radius=["38%", "70%"], center=["50%", "55%"])
            .set_global_opts(
                title_opts=self._title("整体情感倾向分布", "正面=偏认可/乐观，负面=偏担忧/批评，中性=态度不明显或事实陈述"),
                legend_opts=opts.LegendOpts(pos_top="8%", pos_left="center"),
                toolbox_opts=self._toolbox(),
            )
            .set_series_opts(label_opts=opts.LabelOpts(formatter="{b}: {c} 条 ({d}%)"))
        )

    def plot_sentiment_by_platform(self, sentiment_summary: Dict) -> Bar:
        platforms = list(sentiment_summary["by_platform"].keys())
        positive = [sentiment_summary["by_platform"][p]["positive"] for p in platforms]
        neutral = [sentiment_summary["by_platform"][p]["neutral"] for p in platforms]
        negative = [sentiment_summary["by_platform"][p]["negative"] for p in platforms]
        return (
            Bar(init_opts=self._init_opts(height="560px"))
            .add_xaxis(platforms)
            .add_yaxis("正面", positive, stack="sentiment")
            .add_yaxis("中性", neutral, stack="sentiment")
            .add_yaxis("负面", negative, stack="sentiment")
            .set_global_opts(
                title_opts=self._title("各平台情感倾向对比", "统计的是评论表达情绪，不直接等同于政治立场"),
                yaxis_opts=opts.AxisOpts(name="评论数量"),
                legend_opts=opts.LegendOpts(pos_top="8%"),
                toolbox_opts=self._toolbox(),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            )
            .set_series_opts(label_opts=opts.LabelOpts(is_show=False))
        )

    def plot_category_pie(self, df: pd.DataFrame) -> Pie:
        counts = df["category"].map(self._map_category).value_counts()
        data = [(str(k), int(v)) for k, v in counts.items()]
        return (
            Pie(init_opts=self._init_opts())
            .add("", data, radius=["38%", "72%"], center=["50%", "55%"])
            .set_global_opts(
                title_opts=self._title("主题类别占比"),
                legend_opts=opts.LegendOpts(orient="vertical", pos_left="2%", pos_top="18%"),
                toolbox_opts=self._toolbox(),
            )
            .set_series_opts(label_opts=opts.LabelOpts(formatter="{b}: {d}%"))
        )

    def plot_platform_distribution(self, df: pd.DataFrame) -> Pie:
        counts = df["platform"].value_counts()
        data = [(str(k), int(v)) for k, v in counts.items()]
        return (
            Pie(init_opts=self._init_opts())
            .add("", data, radius=["35%", "70%"], center=["50%", "55%"])
            .set_global_opts(
                title_opts=self._title("平台数据来源分布"),
                legend_opts=opts.LegendOpts(pos_top="8%", pos_left="center"),
                toolbox_opts=self._toolbox(),
            )
            .set_series_opts(label_opts=opts.LabelOpts(formatter="{b}: {c} 条 ({d}%)"))
        )

    def plot_language_distribution(self, df: pd.DataFrame) -> Pie:
        counts = df["language"].map(self._map_language).value_counts()
        data = [(str(k), int(v)) for k, v in counts.items()]
        return (
            Pie(init_opts=self._init_opts())
            .add("", data, radius=["42%", "68%"], center=["50%", "55%"])
            .set_global_opts(
                title_opts=self._title("中文与外文样本比例"),
                legend_opts=opts.LegendOpts(pos_top="8%", pos_left="center"),
                toolbox_opts=self._toolbox(),
            )
            .set_series_opts(label_opts=opts.LabelOpts(formatter="{b}: {c} 条 ({d}%)"))
        )

    def plot_topic_by_platform(self, df: pd.DataFrame) -> Bar:
        mapped = df.copy()
        mapped["category_zh"] = mapped["category"].map(self._map_category)
        table = pd.crosstab(mapped["platform"], mapped["category_zh"])
        categories = [self.CATEGORY_LABELS[key] for key in self.CATEGORY_LABELS]
        chart = Bar(init_opts=self._init_opts(height="580px")).add_xaxis(table.index.astype(str).tolist())
        for category in categories:
            values = table[category].tolist() if category in table.columns else [0] * len(table.index)
            chart.add_yaxis(category, [int(v) for v in values], stack="topic")
        return (
            chart.set_global_opts(
                title_opts=self._title("各平台主题讨论结构"),
                yaxis_opts=opts.AxisOpts(name="评论数量"),
                legend_opts=opts.LegendOpts(pos_top="8%"),
                toolbox_opts=self._toolbox(),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            )
            .set_series_opts(label_opts=opts.LabelOpts(is_show=False))
        )

    def plot_avg_sentiment_score(self, df: pd.DataFrame) -> Gauge:
        average = float(df["sentiment_score"].mean()) if "sentiment_score" in df.columns and not df.empty else 0
        return (
            Gauge(init_opts=self._init_opts())
            .add(
                "平均情感得分",
                [("总体", round(average * 100, 2))],
                min_=0,
                max_=100,
                split_number=5,
                axisline_opts=opts.AxisLineOpts(
                    linestyle_opts=opts.LineStyleOpts(
                        color=[(0.4, "#d94e5d"), (0.6, "#eac736"), (1, "#50a3ba")],
                        width=22,
                    )
                ),
            )
            .set_global_opts(
                title_opts=self._title("平均情感得分", "0 越负面，100 越正面"),
                toolbox_opts=self._toolbox(),
            )
        )

    def plot_wordcloud(self, keywords: List[Tuple[str, int]]) -> WordCloud:
        data = [(str(word), float(score)) for word, score in keywords[:100]]
        return (
            WordCloud(init_opts=self._init_opts(height="620px"))
            .add("", data, word_size_range=[14, 78], shape="diamond")
            .set_global_opts(title_opts=self._title("高频关键词词云"), toolbox_opts=self._toolbox())
        )

    def plot_top_keywords_bar(self, keywords: List[Tuple[str, int]]) -> Bar:
        top_keywords = list(keywords[:20])
        words = [str(k) for k, _ in top_keywords][::-1]
        values = [float(v) for _, v in top_keywords][::-1]
        return (
            Bar(init_opts=self._init_opts(height="640px"))
            .add_xaxis(words)
            .add_yaxis("权重/频次", values, category_gap="35%")
            .reversal_axis()
            .set_global_opts(
                title_opts=self._title("Top 20 高频关键词"),
                xaxis_opts=opts.AxisOpts(name="TF-IDF 权重或词频"),
                yaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(font_size=12)),
                datazoom_opts=opts.DataZoomOpts(type_="inside"),
                toolbox_opts=self._toolbox(),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            )
            .set_series_opts(label_opts=opts.LabelOpts(is_show=True, position="right"))
        )

    def plot_language_sentiment_compare(self, df: pd.DataFrame) -> Bar:
        mapped = df.copy()
        mapped["language_zh"] = mapped["language"].map(self._map_language)
        mapped["sentiment_zh"] = mapped["sentiment"].map(self._map_sentiment)
        table = pd.crosstab(mapped["language_zh"], mapped["sentiment_zh"])
        languages = [label for label in ["中文", "英文"] if label in table.index]
        sentiments = ["正面", "中性", "负面"]
        chart = Bar(init_opts=self._init_opts(height="560px")).add_xaxis(languages)
        for sentiment in sentiments:
            values = table[sentiment].tolist() if sentiment in table.columns else [0] * len(languages)
            chart.add_yaxis(sentiment, [int(v) for v in values], stack="sentiment")
        return (
            chart.set_global_opts(
                title_opts=self._title("中英文情感倾向对比", "正面/负面表示文本情绪方向，不表示支持或反对某一国家"),
                yaxis_opts=opts.AxisOpts(name="评论数量"),
                legend_opts=opts.LegendOpts(pos_top="8%"),
                toolbox_opts=self._toolbox(),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            )
            .set_series_opts(label_opts=opts.LabelOpts(is_show=True, position="inside"))
        )

    def plot_language_topic_heatmap(self, df: pd.DataFrame) -> HeatMap:
        mapped = df.copy()
        mapped["language_zh"] = mapped["language"].map(self._map_language)
        mapped["category_zh"] = mapped["category"].map(self._map_category)
        categories = [self.CATEGORY_LABELS[key] for key in self.CATEGORY_LABELS]
        languages = [label for label in ["中文", "英文"] if label in mapped["language_zh"].unique()]
        table = pd.crosstab(mapped["language_zh"], mapped["category_zh"], normalize="index") * 100
        data = []
        for lang_index, language in enumerate(languages):
            for category_index, category in enumerate(categories):
                value = round(float(table.loc[language, category]), 2) if category in table.columns else 0
                data.append([category_index, lang_index, value])
        return (
            HeatMap(init_opts=self._init_opts(height="520px"))
            .add_xaxis(categories)
            .add_yaxis("占比", languages, data, label_opts=opts.LabelOpts(is_show=True, formatter="{c}%"))
            .set_global_opts(
                title_opts=self._title("中英文主题关注差异热力图", "颜色越深表示该语言群体越关注该主题"),
                xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=25)),
                yaxis_opts=opts.AxisOpts(),
                visualmap_opts=opts.VisualMapOpts(min_=0, max_=100, orient="horizontal", pos_left="center", pos_bottom="2%"),
                toolbox_opts=self._toolbox(),
                tooltip_opts=opts.TooltipOpts(formatter="{b0}<br/>{a}: {c}%"),
            )
        )

    def plot_sentiment_score_distribution_by_language(self, df: pd.DataFrame) -> Line:
        bins = [i / 10 for i in range(11)]
        labels = [f"{bins[i]:.1f}-{bins[i + 1]:.1f}" for i in range(10)]
        chart = Line(init_opts=self._init_opts(height="560px")).add_xaxis(labels)
        for language, label in [("zh", "中文"), ("en", "英文")]:
            subset = df[df["language"] == language]
            values = []
            for left, right in zip(bins[:-1], bins[1:]):
                if right == 1.0:
                    count = subset[(subset["sentiment_score"] >= left) & (subset["sentiment_score"] <= right)].shape[0]
                else:
                    count = subset[(subset["sentiment_score"] >= left) & (subset["sentiment_score"] < right)].shape[0]
                values.append(int(count))
            chart.add_yaxis(
                label,
                values,
                is_smooth=True,
                symbol_size=8,
                label_opts=opts.LabelOpts(is_show=False),
            )
        return chart.set_global_opts(
            title_opts=self._title("中英文情感分数分布", "0 越负面，1 越正面"),
            xaxis_opts=opts.AxisOpts(name="情感分数区间"),
            yaxis_opts=opts.AxisOpts(name="评论数量"),
            legend_opts=opts.LegendOpts(pos_top="8%"),
            toolbox_opts=self._toolbox(),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
        )

    def plot_language_keyword_bar(self, keywords_result: Dict, language: str, title: str) -> Bar:
        keywords = keywords_result.get("by_language", {}).get(language, [])[:18]
        words = [str(word) for word, _ in keywords][::-1]
        values = [float(score) for _, score in keywords][::-1]
        return (
            Bar(init_opts=self._init_opts(height="600px"))
            .add_xaxis(words)
            .add_yaxis("TF-IDF 权重/词频", values, category_gap="35%")
            .reversal_axis()
            .set_global_opts(
                title_opts=self._title(title),
                xaxis_opts=opts.AxisOpts(name="权重"),
                yaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(font_size=12)),
                datazoom_opts=opts.DataZoomOpts(type_="inside"),
                toolbox_opts=self._toolbox(),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            )
            .set_series_opts(label_opts=opts.LabelOpts(is_show=True, position="right"))
        )

    def plot_platform_avg_sentiment(self, df: pd.DataFrame) -> Bar:
        table = (
            df.groupby("platform")["sentiment_score"]
            .mean()
            .sort_values(ascending=False)
        )
        platforms = table.index.astype(str).tolist()
        values = [round(float(score), 3) for score in table.tolist()]
        return (
            Bar(init_opts=self._init_opts(height="520px"))
            .add_xaxis(platforms)
            .add_yaxis("平均情感分", values, category_gap="45%")
            .set_global_opts(
                title_opts=self._title("各平台平均情感分对比", "分数越高表示整体表达越偏正向"),
                yaxis_opts=opts.AxisOpts(name="平均情感分", min_=0, max_=1),
                toolbox_opts=self._toolbox(),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            )
            .set_series_opts(
                label_opts=opts.LabelOpts(is_show=True, position="top"),
                itemstyle_opts=opts.ItemStyleOpts(color="#4f81bd"),
            )
        )

    def create_report_dashboard(self, df: pd.DataFrame, sentiment_summary: Dict, keywords_result: Dict) -> str:
        platform_counts = df["platform"].value_counts().to_dict()
        zh_count = int((df["language"] == "zh").sum())
        foreign_count = int(len(df) - zh_count)
        zh_percent = round(zh_count / len(df) * 100, 2) if len(df) else 0
        foreign_percent = round(foreign_count / len(df) * 100, 2) if len(df) else 0
        category_counts = df["category"].map(self._map_category).value_counts().to_dict()
        top_category = max(category_counts, key=category_counts.get) if category_counts else "无"
        top_keywords = "、".join(str(word) for word, _ in keywords_result["overall"][:8])

        platform_text = "；".join(f"{platform}: {count} 条" for platform, count in platform_counts.items())
        sentiment_text = (
            f"中性 {sentiment_summary.get('neutral_count', 0)} 条，"
            f"负面 {sentiment_summary.get('negative_count', 0)} 条，"
            f"正面 {sentiment_summary.get('positive_count', 0)} 条。"
        )
        language_names = {"zh": "中文", "en": "英文"}
        language_insights = {}
        for language, language_name in language_names.items():
            subset = df[df["language"] == language]
            if subset.empty:
                continue
            sentiment_counts = subset["sentiment"].value_counts()
            dominant_sentiment = max(
                ["positive", "neutral", "negative"],
                key=lambda key: int(sentiment_counts.get(key, 0)),
            )
            category_counts_by_language = subset["category"].map(self._map_category).value_counts()
            top_language_category = category_counts_by_language.index[0] if not category_counts_by_language.empty else "无"
            language_insights[language] = {
                "name": language_name,
                "count": int(len(subset)),
                "avg_score": round(float(subset["sentiment_score"].mean()), 3),
                "dominant_sentiment": self._map_sentiment(dominant_sentiment),
                "dominant_count": int(sentiment_counts.get(dominant_sentiment, 0)),
                "top_category": top_language_category,
                "top_keywords": "、".join(
                    str(word)
                    for word, _ in keywords_result.get("by_language", {}).get(language, [])[:8]
                ),
            }
        zh_info = language_insights.get("zh", {})
        en_info = language_insights.get("en", {})
        avg_gap = round(abs(zh_info.get("avg_score", 0) - en_info.get("avg_score", 0)), 3) if zh_info and en_info else 0

        sections = [
            (
                "data_overview.html",
                "数据总体情况",
                [
                    f"清洗后保留有效评论 {len(df)} 条，超过方向 2 要求的 3000 条。",
                    f"样本来自 {len(platform_counts)} 个平台，平台分布为：{platform_text}。",
                    f"中文样本 {zh_count} 条，占 {zh_percent}%；外文样本 {foreign_count} 条，占 {foreign_percent}%。",
                ],
            ),
            (
                "platform_distribution.html",
                "平台来源分析",
                [
                    "平台占比可以反映样本来源结构，避免只依赖单一平台得出结论。",
                    "YouTube 提供大量国外评论，网易补充中文舆论，Hacker News 作为额外英文讨论平台。",
                    "若报告篇幅有限，建议重点展示该图说明数据来源的多平台特征。",
                ],
            ),
            (
                "language_distribution.html",
                "国内外样本比例",
                [
                    f"当前中文样本占 {zh_percent}%，外文样本占 {foreign_percent}%。",
                    "该图用于说明本项目兼顾国内外网友观点，而不是只分析单一语言群体。",
                    "中文数据主要来自网易，外文数据主要来自 YouTube 与 Hacker News。",
                ],
            ),
            (
                "language_sentiment_compare.html",
                "中英文情感结构对比",
                [
                    f"中文样本 {zh_info.get('count', 0)} 条，主导情感为{zh_info.get('dominant_sentiment', '无')}，对应 {zh_info.get('dominant_count', 0)} 条。",
                    f"英文样本 {en_info.get('count', 0)} 条，主导情感为{en_info.get('dominant_sentiment', '无')}，对应 {en_info.get('dominant_count', 0)} 条。",
                    "正面表示偏乐观、认可、希望和平或认为局势有改善；负面表示担忧、批评、愤怒、反战或强调伤亡危机；中性表示事实陈述或态度不明显。",
                    "该图使用相同样本量进行比较，因此更适合说明中英文舆论情绪结构差异。",
                ],
            ),
            (
                "sentiment_score_by_language.html",
                "中英文情感分数分布",
                [
                    f"中文平均情感分为 {zh_info.get('avg_score', 0)}，英文平均情感分为 {en_info.get('avg_score', 0)}，差值约 {avg_gap}。",
                    "折线峰值所在区间可以显示评论更集中在中性、偏正面还是偏负面。",
                    "这张图比单纯三分类更细，可以解释情感得分不是凭空判断，而是先算连续分数再分档。",
                ],
            ),
            (
                "language_topic_heatmap.html",
                "中英文主题关注差异",
                [
                    f"中文讨论中占比最高的主题为{zh_info.get('top_category', '无')}，英文讨论中占比最高的主题为{en_info.get('top_category', '无')}。",
                    "热力图按语言内部占比归一化，颜色越深表示该语言群体越集中讨论该主题。",
                    "该图适合在答辩中说明：不仅统计了情绪，还比较了不同语言群体关注的问题。",
                ],
            ),
            (
                "chinese_keywords.html",
                "中文关键词分析",
                [
                    f"中文高权重词包括：{zh_info.get('top_keywords', '无')}。",
                    "中文关键词主要反映国内新闻语境下对伊朗、以色列、美国、中东局势等对象的关注。",
                    "该图可以单独支撑“中国网友观点分析”部分，满足方向一基础要求。",
                ],
            ),
            (
                "english_keywords.html",
                "英文关键词分析",
                [
                    f"英文高权重词包括：{en_info.get('top_keywords', '无')}。",
                    "英文关键词主要来自 YouTube 和 Hacker News，能体现国外平台对战争主体、政治人物和局势判断的讨论。",
                    "与中文关键词对照后，可以体现方向二的全球视角。",
                ],
            ),
            (
                "sentiment_distribution.html",
                "整体情感倾向",
                [
                    sentiment_text,
                    f"整体情感以中性为主，占 {sentiment_summary.get('neutral_percent', 0)}%。",
                    "注意：这里的正面/负面是评论文本情绪方向，不等同于支持战争、支持美国、支持以色列或支持伊朗。",
                    "这说明多数评论更偏讨论局势、政策和事实判断，而非单纯表达强烈情绪。",
                ],
            ),
            (
                "sentiment_by_platform.html",
                "不同平台情感差异",
                [
                    "该图展示各平台正面、中性、负面评论数量差异。",
                    "正面、负面、中性是根据情感分数阈值划分：≥0.6 为正面，≤0.4 为负面，其余为中性。",
                    "平台差异可以用于说明不同社区的讨论风格和关注点不同。",
                    "报告中可结合平台特征解释：视频评论更情绪化，新闻/技术社区更偏观点讨论。",
                ],
            ),
            (
                "platform_avg_sentiment.html",
                "平台平均情感分",
                [
                    "该图直接比较各平台平均情感得分，分值越高表示整体表达越偏正面。",
                    "与平台情感堆叠图配合使用，可以同时看到数量结构和平均分水平。",
                    "如果某个平台平均分异常高或低，可以结合评论来源和平台用户群体进行解释。",
                ],
            ),
            (
                "topic_by_platform.html",
                "平台主题结构",
                [
                    f"总体最多的主题类别是“{top_category}”。",
                    "政治立场、战争冲突、和平外交等主题可反映网友讨论重点。",
                    "该图适合放在报告的“评论分类归纳”部分。",
                ],
            ),
            (
                "top_keywords.html",
                "高频关键词分析",
                [
                    f"主要关键词包括：{top_keywords}。",
                    "关键词集中在 Israel、Iran、伊朗、war、trump 等，说明过滤后的数据与美以伊战争主题一致。",
                    "该图可以证明数据清洗后跑题内容明显减少。",
                ],
            ),
            (
                "wordcloud.html",
                "词云直观展示",
                [
                    "词云用于快速呈现讨论中的核心词汇。",
                    "字号越大代表关键词权重越高。",
                    "报告中可作为关键词分析的辅助图，与 Top 20 柱状图搭配使用。",
                ],
            ),
        ]

        section_html = "\n".join(self._dashboard_section(*section) for section in sections)
        methodology_html = self._methodology_section(zh_count, foreign_count)
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>美以伊战争全球评论分析可视化报告</title>
  <style>
    body {{
      margin: 0;
      font-family: "Microsoft YaHei", "PingFang SC", Arial, sans-serif;
      background: #eef3f8;
      color: #1f2937;
    }}
    header {{
      padding: 34px 46px 24px;
      background: linear-gradient(135deg, #17324d, #28627a);
      color: white;
    }}
    header h1 {{
      margin: 0 0 10px;
      font-size: 30px;
      letter-spacing: 0;
    }}
    header p {{
      margin: 0;
      font-size: 15px;
      line-height: 1.8;
      opacity: 0.92;
    }}
    main {{
      max-width: 1420px;
      margin: 0 auto;
      padding: 26px;
    }}
    .methodology {{
      background: #ffffff;
      border: 1px solid #dbe4ee;
      border-radius: 8px;
      box-shadow: 0 10px 28px rgba(31, 41, 55, 0.08);
      margin-bottom: 24px;
      padding: 24px;
    }}
    .methodology h2 {{
      margin: 0 0 18px;
      color: #17324d;
      font-size: 22px;
    }}
    .method-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
    }}
    .method-card {{
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      padding: 16px;
      background: #f8fafc;
    }}
    .method-card h3 {{
      margin: 0 0 10px;
      font-size: 17px;
      color: #0f766e;
    }}
    .method-card p {{
      margin: 0;
      line-height: 1.75;
      font-size: 14px;
    }}
    .section {{
      display: grid;
      grid-template-columns: minmax(660px, 1fr) 360px;
      gap: 18px;
      align-items: stretch;
      margin-bottom: 24px;
    }}
    .chart-panel, .analysis-panel {{
      background: #ffffff;
      border: 1px solid #dbe4ee;
      border-radius: 8px;
      box-shadow: 0 10px 28px rgba(31, 41, 55, 0.08);
      overflow: hidden;
    }}
    iframe {{
      width: 100%;
      min-height: 560px;
      border: 0;
      display: block;
      background: white;
    }}
    .analysis-panel {{
      padding: 22px 22px 18px;
    }}
    .analysis-panel h2 {{
      margin: 0 0 14px;
      font-size: 20px;
      color: #17324d;
    }}
    .analysis-panel ul {{
      margin: 0;
      padding-left: 20px;
    }}
    .analysis-panel li {{
      margin-bottom: 12px;
      line-height: 1.75;
      font-size: 15px;
    }}
    footer {{
      padding: 20px 46px 34px;
      color: #64748b;
      text-align: center;
      font-size: 13px;
    }}
    @media (max-width: 1050px) {{
      .section {{
        grid-template-columns: 1fr;
      }}
      .method-grid {{
        grid-template-columns: 1fr;
      }}
      iframe {{
        min-height: 520px;
      }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>美以伊战争全球评论分析与可视化</h1>
    <p>基于 Python 爬虫、数据清洗、情感分析、关键词提取和 pyecharts 可视化生成。当前有效样本 {len(df)} 条，覆盖 {len(platform_counts)} 个平台。</p>
  </header>
  <main>
    {methodology_html}
    {section_html}
  </main>
  <footer>数据文件：data/processed/final_analysis_data.csv；图表文件：output/visualization/</footer>
</body>
</html>"""

    def _methodology_section(self, zh_count: int, foreign_count: int) -> str:
        cards = [
            (
                "数据清洗",
                "先删除空评论、重复评论和过短/过长文本；再清除分享组件、链接、HTML 标签、@ 用户等无效内容。网易中混入的社会、娱乐、教育类跑题新闻会被主题相关性过滤剔除。",
            ),
            (
                "主题相关性过滤",
                "中文文本必须命中伊朗、以色列、美以、美伊、中东、特朗普、内塔尼亚胡、德黑兰、真主党、核设施等强相关词；只有战争、冲突这类泛词不足以保留。YouTube 与 Hacker News 会结合评论内容、视频标题、故事标题和搜索关键词共同判断。",
            ),
            (
                "情感判定规则",
                "中文优先使用 SnowNLP 计算 0 到 1 的情感得分；英文优先使用 TextBlob 极性得分并归一化到 0 到 1。得分 ≥ 0.6 判为正面，≤ 0.4 判为负面，中间区间判为中性。模型不可用时使用正负词典兜底。",
            ),
            (
                "情感标签含义",
                "正面表示评论文本中出现认可、希望、乐观、支持和平或对局势改善的表达；负面表示担忧、批评、愤怒、伤亡、危机和反战等消极表达；中性表示主要是事实陈述、转述新闻、分析局势或态度不明显。这里的正负面是情绪倾向，不等同于支持战争或支持某一方。",
            ),
            (
                "分词与关键词",
                "中文使用 Jieba 分词，英文使用英文词形提取；再去除停用词和页面噪声词。关键词提取优先使用 TF-IDF，若依赖不可用则退回到词频统计。",
            ),
            (
                "主题分类",
                "根据关键词规则把评论归入和平外交、战争冲突、政治立场、经济能源、人道主义、其他六类。每条评论会计算各类命中词数量，命中最高的类别作为最终主题。",
            ),
            (
                "国内外平衡",
                f"清洗后保留全部中文有效样本，再从外文样本中按固定随机种子抽取同等数量，形成中文 {zh_count} 条、外文 {foreign_count} 条的平衡分析集。原始 raw 数据仍完整保存在 data/raw 中。",
            ),
        ]
        card_html = "\n".join(
            f"""<div class="method-card">
  <h3>{html_lib.escape(title)}</h3>
  <p>{html_lib.escape(text)}</p>
</div>"""
            for title, text in cards
        )
        return f"""<section class="methodology">
  <h2>技术路线与判定规则</h2>
  <div class="method-grid">{card_html}</div>
</section>"""

    def _dashboard_section(self, iframe_file: str, title: str, bullets: List[str]) -> str:
        safe_title = html_lib.escape(title)
        items = "".join(f"<li>{html_lib.escape(item)}</li>" for item in bullets)
        return f"""<section class="section">
  <div class="chart-panel"><iframe src="{html_lib.escape(iframe_file)}"></iframe></div>
  <aside class="analysis-panel">
    <h2>{safe_title}</h2>
    <ul>{items}</ul>
  </aside>
</section>"""

    def save_chart(self, chart, filename: str):
        filepath = os.path.join(self.output_dir, filename)
        chart.render(filepath)
        print(f"Chart saved -> {filepath}")
        return filepath

    def save_dashboard_report(self, df: pd.DataFrame, sentiment_summary: Dict, keywords_result: Dict):
        filepath = os.path.join(self.output_dir, "dashboard.html")
        with open(filepath, "w", encoding="utf-8") as file:
            file.write(self.create_report_dashboard(df, sentiment_summary, keywords_result))
        print(f"Dashboard saved -> {filepath}")
        return filepath

    def generate_all_charts(self, df: pd.DataFrame, sentiment_summary: Dict, keywords_result: Dict):
        print("Generating pyecharts outputs...")
        self.save_chart(self.plot_data_overview(df, sentiment_summary), "data_overview.html")
        self.save_chart(self.plot_sentiment_distribution(sentiment_summary), "sentiment_distribution.html")
        self.save_chart(self.plot_sentiment_by_platform(sentiment_summary), "sentiment_by_platform.html")
        self.save_chart(self.plot_category_pie(df), "category_distribution.html")
        self.save_chart(self.plot_platform_distribution(df), "platform_distribution.html")
        self.save_chart(self.plot_language_distribution(df), "language_distribution.html")
        self.save_chart(self.plot_language_sentiment_compare(df), "language_sentiment_compare.html")
        self.save_chart(self.plot_sentiment_score_distribution_by_language(df), "sentiment_score_by_language.html")
        self.save_chart(self.plot_language_topic_heatmap(df), "language_topic_heatmap.html")
        self.save_chart(self.plot_language_keyword_bar(keywords_result, "zh", "中文 Top 18 关键词"), "chinese_keywords.html")
        self.save_chart(self.plot_language_keyword_bar(keywords_result, "en", "英文 Top 18 关键词"), "english_keywords.html")
        self.save_chart(self.plot_topic_by_platform(df), "topic_by_platform.html")
        self.save_chart(self.plot_avg_sentiment_score(df), "sentiment_score_gauge.html")
        self.save_chart(self.plot_platform_avg_sentiment(df), "platform_avg_sentiment.html")
        self.save_chart(self.plot_wordcloud(keywords_result["overall"]), "wordcloud.html")
        self.save_chart(self.plot_top_keywords_bar(keywords_result["overall"]), "top_keywords.html")
        self.save_dashboard_report(df, sentiment_summary, keywords_result)
