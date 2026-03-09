"""Make Comics Fly — AI漫剧平台定义

当前支持：
- hongguo_comic: 红果漫剧 (hongguoduanju.com tab=2)
"""

PLATFORMS = {
    "hongguo_comic": {
        "name_zh": "红果漫剧",
        "name_en": "Hongguo Comic Drama",
        "region": "cn",
        "url": "https://www.hongguoduanju.com/category?tab=2",
        "company": "字节跳动 (ByteDance/番茄小说)",
        "description_zh": "红果短剧平台漫剧专区 (tab=2)，SSR API 直接提取，无需 Playwright",
        "status": "available",
    },
}


def get_platform(platform_id):
    return PLATFORMS.get(platform_id)


def get_platform_display(platform_id, lang="zh"):
    p = PLATFORMS.get(platform_id)
    if not p:
        return platform_id
    return p.get(f"name_{lang}", p["name_en"])


def list_platforms(status=None):
    result = []
    for pid, info in PLATFORMS.items():
        if status and info.get("status") != status:
            continue
        result.append({"id": pid, "info": info})
    return result
