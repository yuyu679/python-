# 基于 Python 的全球网友对美以伊战争评论分析与可视化

本项目对应大作业方向 2：采集国内外平台中与“美以伊战争 / Israel Iran war”相关的评论或公开讨论文本，完成数据清洗、分词、情感分析、关键词提取、主题归类和 pyecharts 可视化。

## 当前最终平台

最终保留 3 个稳定数据来源：

- `netease`：网易公开新闻搜索与文章段落，作为中文讨论文本来源。
- `youtube`：YouTube Data API 评论，作为国外非中文平台来源。
- `hackernews`：Hacker News Algolia 公共 API 评论，补充国外英文讨论。

方向 2 要求已经满足：

- 有效评论数：3154 条。
- 平台数：3 个。
- 国外非中文平台：YouTube、Hacker News。
- 中英文样本：中文 1577 条，英文 1577 条。
- 可视化：全部使用 pyecharts 输出 HTML。

## 项目结构

```text
main.py                         主程序入口
config.py                       路径、关键词、爬虫和分析参数配置
requirements.txt                依赖列表
cookies.local.example.json      本地密钥示例
src/crawler/                    网易、YouTube、Hacker News 爬虫
src/preprocessing/              数据清洗和分词
src/analysis/                   情感分析、关键词提取、主题分类
src/visualization/              pyecharts 图表和 dashboard 生成
data/raw/                       原始采集 CSV
data/processed/                 合并和最终分析 CSV
output/visualization/           HTML 可视化结果
output/analysis_summary.json    统计摘要和结论
```

## PyCharm 运行方式

解释器建议选择：

```text
D:\Python\python.exe
```

运行配置建议：

```text
Script path:
C:\Users\12903\Desktop\python大作业\main.py

Working directory:
C:\Users\12903\Desktop\python大作业

Parameters:
--use-existing
```

`--use-existing` 会直接使用已有合并数据重新清洗、分析和生成网页，不重新爬虫，最稳定。

## 命令行运行

使用已有数据重新分析：

```bash
python main.py --use-existing
```

读取 `data/raw` 下历史原始数据重新分析：

```bash
python main.py --use-raw-history
```

只运行指定平台爬虫：

```bash
python main.py --platforms netease youtube hackernews
```

## YouTube API Key

如果需要重新采集 YouTube 评论，把 `cookies.local.example.json` 复制为 `cookies.local.json`，并填写：

```json
{
  "youtube_api_key": "你的 YouTube Data API Key"
}
```

`cookies.local.json` 可能包含个人密钥，不建议提交给老师。

## 输出结果

运行成功后重点查看：

```text
data/processed/final_analysis_data.csv
output/analysis_summary.json
output/visualization/dashboard.html
```

展示作业时优先打开：

```text
output/visualization/dashboard.html
```

该网页包含总体概览、平台分布、中英文情感对比、中英文主题热力图、关键词词云、中文关键词、英文关键词和技术细节说明。
