"""Make Comics Fly — Analyzer"""

import json
from datetime import datetime, timedelta, timezone

from database import (
    get_comics_at, get_previous_crawl_time, get_latest_crawl_time,
    get_all_crawl_times, get_all_chart_keys_at, get_db
)
from config import RANK_SURGE_THRESHOLD, REPORT_MAX_ITEMS


def analyze_chart_changes(platform, chart_type, current_time, previous_time):
    """Compare two crawls and find changes."""
    current = get_comics_at(current_time, platform, chart_type)
    previous = get_comics_at(previous_time, platform, chart_type) if previous_time else []

    prev_map = {d['comic_id']: d for d in previous}
    curr_map = {d['comic_id']: d for d in current}

    changes = {
        'new_entries': [],
        'surges': [],
        'drops': [],
        'exits': [],
        'top_movers_up': [],
        'top_movers_down': [],
        'stable_top': [],
    }

    for item in current:
        cid = item['comic_id']
        if cid not in prev_map:
            changes['new_entries'].append(item)
        else:
            prev_rank = prev_map[cid]['rank']
            curr_rank = item['rank']
            diff = prev_rank - curr_rank  # positive = moved up

            if diff >= RANK_SURGE_THRESHOLD:
                changes['surges'].append({**item, 'prev_rank': prev_rank, 'rank_change': diff})
            elif diff <= -RANK_SURGE_THRESHOLD:
                changes['drops'].append({**item, 'prev_rank': prev_rank, 'rank_change': diff})

            if diff > 0:
                changes['top_movers_up'].append({**item, 'prev_rank': prev_rank, 'rank_change': diff})
            elif diff < 0:
                changes['top_movers_down'].append({**item, 'prev_rank': prev_rank, 'rank_change': diff})
            else:
                if curr_rank <= 10:
                    changes['stable_top'].append(item)

    for cid, item in prev_map.items():
        if cid not in curr_map:
            changes['exits'].append(item)

    changes['surges'].sort(key=lambda x: x['rank_change'], reverse=True)
    changes['drops'].sort(key=lambda x: x['rank_change'])
    changes['top_movers_up'].sort(key=lambda x: x['rank_change'], reverse=True)
    changes['top_movers_down'].sort(key=lambda x: x['rank_change'])
    changes['new_entries'].sort(key=lambda x: x['rank'])

    return changes


def generate_full_analysis(crawl_time=None):
    """Generate complete analysis for all charts at given crawl_time."""
    if not crawl_time:
        crawl_time = get_latest_crawl_time()
    if not crawl_time:
        return None

    chart_keys = get_all_chart_keys_at(crawl_time)

    analysis = {
        'crawl_time': crawl_time,
        'charts': {},
    }

    for platform, chart_type in chart_keys:
        key = f"{platform}_{chart_type}"
        prev_time = get_previous_crawl_time(crawl_time, platform, chart_type)
        changes = analyze_chart_changes(platform, chart_type, crawl_time, prev_time)
        analysis['charts'][key] = {
            'platform': platform,
            'chart_type': chart_type,
            'changes': changes,
            'previous_time': prev_time,
        }

    return analysis


if __name__ == "__main__":
    analysis = generate_full_analysis()
    if analysis:
        print(f"Analysis for: {analysis['crawl_time']}")
        for key, data in analysis['charts'].items():
            ch = data['changes']
            print(f"\n--- {key} ---")
            print(f"  新上榜: {len(ch['new_entries'])}")
            print(f"  飙升(≥{RANK_SURGE_THRESHOLD}): {len(ch['surges'])}")
            print(f"  下跌(≥{RANK_SURGE_THRESHOLD}): {len(ch['drops'])}")
            print(f"  跌出: {len(ch['exits'])}")
    else:
        print("暂无数据，请先运行爬虫。")
