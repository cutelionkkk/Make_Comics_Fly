"""Make Comics Fly — Report Generator"""

import json
from datetime import datetime
from collections import Counter

from analyzer import generate_full_analysis
from database import get_comics_at, get_latest_crawl_time
from config import REPORT_MAX_ITEMS

CHART_LABELS = {
    "recommend": "🌟 推荐榜",
    "hot":       "🔥 最热榜",
    "new":       "🆕 最新榜",
}

PLATFORM_LABELS = {
    "hongguo_comic":     "红果漫剧",
    "hongguo_comic_hot": "红果漫剧",
    "hongguo_comic_new": "红果漫剧",
}


def _fmt_ep(n):
    if not n:
        return ""
    return f"全{n}集" if n else ""


def _parse_tags(style_str, extra_json_str=None):
    tags = []
    if style_str:
        tags = [t.strip() for t in style_str.split(',') if t.strip()][:3]
    if not tags and extra_json_str:
        try:
            extra = json.loads(extra_json_str)
            tags = extra.get('tags', [])[:3]
        except Exception:
            pass
    return tags


def _generate_chart_message(platform, chart_type, crawl_time, chart_data, max_len=3900):
    comics = get_comics_at(crawl_time, platform, chart_type)
    if not comics:
        return ''

    pname = PLATFORM_LABELS.get(platform, platform)
    clabel = CHART_LABELS.get(chart_type, chart_type)

    try:
        dt = datetime.fromisoformat(crawl_time.replace('Z', '+00:00'))
        time_str = dt.strftime('%Y-%m-%d %H:%M UTC')
    except Exception:
        time_str = crawl_time

    lines = []
    lines.append(f"🎨 {pname} {clabel} — {time_str}\n")

    changes = chart_data.get('changes', {})
    has_history = bool(chart_data.get('previous_time'))

    # ── 变动分析 ──
    if not has_history:
        lines.append('📸 首次快照，下次抓取后显示变动分析')
    else:
        prev_comics = get_comics_at(chart_data['previous_time'], platform, chart_type)
        prev_map = {c['comic_id']: c['rank'] for c in prev_comics}

        movers_up, movers_down, new_entries = [], [], []
        THRESHOLD = 5  # 漫剧榜单较小，用5档位

        for c in comics:
            cid = c['comic_id']
            if cid not in prev_map:
                new_entries.append(c)
            else:
                diff = prev_map[cid] - c['rank']
                if diff >= THRESHOLD:
                    movers_up.append({**c, 'prev_rank': prev_map[cid], 'rank_change': diff})
                elif diff <= -THRESHOLD:
                    movers_down.append({**c, 'prev_rank': prev_map[cid], 'rank_change': diff})

        exits = [c for c in prev_comics if c['comic_id'] not in {x['comic_id'] for x in comics}]
        movers_up.sort(key=lambda x: x['rank_change'], reverse=True)
        movers_down.sort(key=lambda x: x['rank_change'])
        new_entries.sort(key=lambda x: x['rank'])

        lines.append('📈 名次变动（±5以上）')
        if movers_up:
            for c in movers_up[:5]:
                tags = _parse_tags(c.get('style'), c.get('extra_json'))
                tag_str = f" [{'/'.join(tags[:2])}]" if tags else ''
                lines.append(f"  ⬆️ +{c['rank_change']} {c['title']}{tag_str} #{c['prev_rank']}→#{c['rank']}")
        else:
            lines.append('  （无大幅上升）')

        if movers_down:
            for c in movers_down[:5]:
                lines.append(f"  ⬇️ {c['rank_change']} {c['title']} #{c['prev_rank']}→#{c['rank']}")

        if new_entries:
            names = [f"{c['title']}(#{c['rank']})" for c in new_entries[:4]]
            suffix = f' 等{len(new_entries)}部' if len(new_entries) > 4 else ''
            lines.append(f"  🆕 新上榜: {', '.join(names)}{suffix}")

        if exits:
            names = [c['title'] for c in exits[:3]]
            suffix = f' 等{len(exits)}部' if len(exits) > 3 else ''
            lines.append(f"  🚪 跌出: {', '.join(names)}{suffix}")

        if not movers_up and not movers_down and not new_entries:
            lines.append('  本轮榜单较为稳定')

    lines.append('')

    # ── Top 榜单 ──
    top_n = min(20, len(comics))
    lines.append(f'🏆 热门漫剧 Top {top_n}')
    for c in comics[:top_n]:
        tags = _parse_tags(c.get('style'), c.get('extra_json'))
        tag_str = f" [{'/'.join(tags[:2])}]" if tags else ''
        ep_str = f" {_fmt_ep(c.get('last_ep'))}" if c.get('last_ep') else ''
        lines.append(f"  #{c['rank']} {c['title']}{tag_str}{ep_str}")

    lines.append('')

    # ── 标签分布 ──
    tag_counter = Counter()
    for c in comics:
        tags = _parse_tags(c.get('style'), c.get('extra_json'))
        for t in tags:
            tag_counter[t] += 1

    if tag_counter:
        lines.append('🏷️ 热门标签 Top 10')
        for tag, cnt in tag_counter.most_common(10):
            bar = '█' * min(cnt // 2, 10)
            lines.append(f"  {tag}：{cnt}部 {bar}")

    lines.append('')
    lines.append('⚠️ 注：红果网页端不暴露播放量，排名基于平台算法')

    msg = '\n'.join(lines)
    if len(msg) > max_len:
        msg = msg[:max_len - 20] + '\n…（已截断）'
    return msg


def generate_report_parts(crawl_time=None, max_len=3900):
    """Generate one message per chart."""
    analysis = generate_full_analysis(crawl_time)
    if not analysis:
        return ['❌ 暂无数据，请先运行爬虫。']

    ct = analysis['crawl_time']
    parts = []
    for key in sorted(analysis['charts'].keys()):
        data = analysis['charts'][key]
        platform = data['platform']
        chart_type = data['chart_type']
        msg = _generate_chart_message(platform, chart_type, ct, data, max_len)
        if msg:
            parts.append(msg)

    return parts or ['⚠️ 榜单数据为空，请检查爬虫。']


def generate_report(crawl_time=None):
    parts = generate_report_parts(crawl_time)
    sep = '\n\n' + '─' * 40 + '\n\n'
    return sep.join(parts)


if __name__ == '__main__':
    parts = generate_report_parts()
    for i, p in enumerate(parts, 1):
        print(f'\n{"="*50}\nPART {i}\n{"="*50}')
        print(p)
