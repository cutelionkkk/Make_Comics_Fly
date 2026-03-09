"""Make Comics Fly — Crawlers for AI Comic Drama platforms"""

import json
import re
import time
import traceback
from datetime import datetime, timezone

try:
    from scrapling.fetchers import Fetcher as ScraplingFetcher
    _USE_SCRAPLING = True
except ImportError:
    import requests
    _USE_SCRAPLING = False


def _http_get(url, headers=None, timeout=30):
    """Unified HTTP GET, Scrapling preferred, requests as fallback."""
    if _USE_SCRAPLING:
        page = ScraplingFetcher.get(url, headers=headers or {}, timeout=timeout)
        if page.status not in (200, 301, 302):
            raise Exception(f"HTTP {page.status}")
        return page
    else:
        resp = requests.get(url, headers=headers or {}, timeout=timeout)
        resp.raise_for_status()
        resp.status = resp.status_code
        return resp


from config import TOP_N, load_settings
from database import insert_comics, log_crawl, init_db
from platforms import PLATFORMS, get_platform_display


HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                  'AppleWebKit/537.36 (KHTML, like Gecko) '
                  'Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Referer': 'https://www.hongguoduanju.com/',
}


# ============================================================
# 红果漫剧 Crawler (SSR API, tab=2)
# ============================================================

def crawl_hongguo_comic(top_n=None, sort_type=0):
    """Crawl 红果漫剧 (Hongguo Comic Drama) hot list via SSR API.

    红果平台的漫剧专区通过 tab=2 参数区分：
      GET /category?__loader=category_page&__ssrDirect=true&tab=2
    返回 categoryData.recommendList，包含当前热门漫剧列表（约76部）。

    字段说明：
      - series_id: 漫剧唯一 ID
      - series_name: 漫剧标题
      - series_cover: 封面图 URL
      - series_intro: 简介
      - tags: 标签列表
      - episode_cnt: 总集数
      - accessible_episode_cnt: 免费集数
      - sort_type=0 (默认推荐) | sort_type=1 (最热) | sort_type=2 (最新)

    ⚠️ 注意：红果漫剧网页端不暴露播放量/点赞量等具体数字，
    热度排序由平台算法决定，页面位置即代表热度权重。
    """
    top_n = top_n or TOP_N

    url = (
        "https://www.hongguoduanju.com/category"
        f"?__loader=category_page&__ssrDirect=true&tab=2&sort_type={sort_type}"
    )

    try:
        resp = _http_get(url, headers=HEADERS, timeout=30)
        data = resp.json()
    except Exception as e:
        print(f"  ❌ 红果漫剧: 请求失败: {e}")
        return []

    try:
        category_data = data.get('categoryData', {})
        drama_list = category_data.get('recommendList', [])
    except (KeyError, AttributeError) as e:
        print(f"  ❌ 红果漫剧: 数据结构异常: {e}")
        return []

    if not drama_list:
        print("  ❌ 红果漫剧: recommendList 为空")
        return []

    results = []
    for rank, item in enumerate(drama_list[:top_n], 1):
        series_id = str(item.get('series_id', ''))
        if not series_id:
            continue

        tags = item.get('tags', []) or []
        # 判断是否为漫改剧
        is_comic_adapt = any(
            k in t for t in tags
            for k in ['漫改', '小说漫改', '漫画', '漫剧', 'AI漫', '动漫', '二次元']
        )

        results.append({
            'rank': rank,
            'comic_id': series_id,
            'title': item.get('series_name', ''),
            'author': None,  # 红果网页端不暴露作者
            'style': ', '.join(tags[:4]) if tags else None,
            'fans': None,  # 不暴露播放量
            'last_ep': item.get('episode_cnt'),
            'is_finish': 0,  # 红果不暴露完结状态
            'cover_url': item.get('series_cover', ''),
            'extra_json': json.dumps({
                'source': 'hongguoduanju.com',
                'tab': 2,
                'sort_type': sort_type,
                'series_intro': (item.get('series_intro') or '')[:300],
                'episode_cnt': item.get('episode_cnt', 0),
                'accessible_episode_cnt': item.get('accessible_episode_cnt', 0),
                'tags': tags,
                'is_comic_adapt': is_comic_adapt,
                'note': '红果网页端不暴露播放量，排名基于平台算法编辑排序',
            }, ensure_ascii=False),
        })

    # 同时也抓"最热"榜 (sort_type=1)，作为第二个 chart_type
    print(f"  📍 {len(results)} 部漫剧 (sort_type={sort_type})")
    if any(r['style'] and '漫改' in (r['style'] or '') for r in results):
        comic_cnt = sum(1 for r in results if r['extra_json'] and '"is_comic_adapt": true' in r['extra_json'])
        print(f"  🎨 其中漫改/AI漫剧: {comic_cnt} 部")
    print("  ⚠️  注意：红果网页端不暴露播放量，热度排序基于平台算法")
    return results


def crawl_hongguo_comic_hot(top_n=None):
    """最热榜 (sort_type=1)"""
    print("  📊 抓取最热榜...")
    return crawl_hongguo_comic(top_n=top_n, sort_type=1)


def crawl_hongguo_comic_new(top_n=None):
    """最新榜 (sort_type=2)"""
    print("  🆕 抓取最新榜...")
    return crawl_hongguo_comic(top_n=top_n, sort_type=2)


# ============================================================
# Crawlers registry
# ============================================================

CRAWLERS = {
    "hongguo_comic":     (crawl_hongguo_comic,     "recommend"),   # 默认推荐
    "hongguo_comic_hot": (crawl_hongguo_comic_hot, "hot"),         # 最热
    "hongguo_comic_new": (crawl_hongguo_comic_new, "new"),         # 最新
}


def run_full_crawl():
    """Run a full crawl of all configured platforms."""
    init_db()
    settings = load_settings()
    crawl_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    platforms = settings.get("platforms", ["hongguo_comic", "hongguo_comic_hot"])
    top_n = settings.get("top_n", TOP_N)

    print(f"\n🕐 Crawl started at {crawl_time}")
    print(f"📋 Platforms: {', '.join(platforms)}")
    print("=" * 50)

    total = 0
    errors = []

    for platform_key in platforms:
        entry = CRAWLERS.get(platform_key)
        if not entry:
            print(f"\n❌ Unknown platform: {platform_key}")
            errors.append(f"{platform_key}: unknown")
            continue

        crawler_fn, chart_type = entry
        display = get_platform_display(platform_key.split('_')[0] + '_' + '_'.join(platform_key.split('_')[1:3]))
        if not display or display == platform_key:
            display = platform_key.replace('_', ' ').title()

        print(f"\n🎨 {display} ({chart_type})")

        t0 = time.time()
        try:
            items = crawler_fn(top_n)
            dt = time.time() - t0

            if items:
                # 存储时平台=platform_key，chart_type=chart_type
                from database import insert_comics as _ins
                n = _ins(crawl_time, platform_key, chart_type, items)
                log_crawl(crawl_time, platform_key, chart_type, n, 'ok', duration=dt)
                print(f"  ✅ {n} 部漫剧已保存 ({dt:.1f}s)")
                total += n
            else:
                log_crawl(crawl_time, platform_key, chart_type, 0, 'error', 'No results', duration=dt)
                errors.append(f"{display}: 无数据")
                print(f"  ⚠️ 无数据")
        except Exception as e:
            dt = time.time() - t0
            log_crawl(crawl_time, platform_key, chart_type, 0, 'error', str(e), duration=dt)
            errors.append(f"{display}: {e}")
            print(f"  ❌ {e}")
            traceback.print_exc()

    print(f"\n{'=' * 50}")
    print(f"📊 完成: {total} 条记录，{len(platforms)} 个榜单")
    if errors:
        print(f"⚠️ {len(errors)} 个错误:")
        for e in errors:
            print(f"   - {e}")

    return crawl_time, total, errors


if __name__ == "__main__":
    run_full_crawl()
