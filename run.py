#!/usr/bin/env python3
"""
Make Comics Fly — Main entry point

Usage:
  python run.py               # 抓取 + 分析 + 报告
  python run.py --crawl       # 仅抓取
  python run.py --report      # 仅生成报告
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crawler import run_full_crawl
from report import generate_report_parts
from database import init_db


def main():
    args = set(sys.argv[1:])
    init_db()

    if '--help' in args or '-h' in args:
        print(__doc__)
        return

    crawl_only = '--crawl' in args
    report_only = '--report' in args

    if not any([crawl_only, report_only]):
        crawl_only = report_only = True

    crawl_time = None

    if crawl_only:
        print("🎨 Make Comics Fly — 开始抓取漫剧榜单\n")
        crawl_time, total, errors = run_full_crawl()
        if total == 0:
            print("\n❌ 无数据收集到，退出。")
            sys.exit(1)

    if report_only:
        print("\n📊 生成报告...")
        parts = generate_report_parts(crawl_time)
        for i, part in enumerate(parts, 1):
            print(f"\n{'='*50}\nPart {i}\n{'='*50}")
            print(part)


if __name__ == "__main__":
    main()
