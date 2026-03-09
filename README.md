# Make Comics Fly 🎨

> 国内 AI 漫剧榜单追踪器，仿照 Fire_short_drama 结构构建

## 当前支持平台

| 平台 | 状态 | 说明 |
|------|------|------|
| 红果漫剧 | ✅ 可用 | SSR API 直接提取，无需 Playwright |

红果漫剧通过 `hongguoduanju.com/category?tab=2` 的 SSR 数据接口抓取：
- **推荐榜** (sort_type=0)：平台默认推荐排序
- **最热榜** (sort_type=1)：热度排序

## 安装

```bash
pip install -r requirements.txt
```

## 使用

```bash
# 抓取 + 生成报告
python run.py

# 仅抓取
python run.py --crawl

# 仅生成报告（需先抓过数据）
python run.py --report
```

## 数据说明

⚠️ 红果漫剧网页端**不暴露播放量/点赞量**等具体数据，排名完全基于平台算法。

## 数据结构

每部漫剧包含：
- `title`: 漫剧名称
- `style`: 题材标签（逗号分隔）
- `last_ep`: 集数
- `tags`: 完整标签列表（JSON）
- `is_comic_adapt`: 是否为漫改剧

## 项目结构

```
Make_Comics_Fly/
├── run.py          # 入口
├── crawler.py      # 爬虫（红果漫剧 SSR API）
├── analyzer.py     # 变动分析
├── report.py       # 报告生成
├── database.py     # SQLite
├── config.py       # 配置
├── platforms.py    # 平台定义
└── requirements.txt
```
