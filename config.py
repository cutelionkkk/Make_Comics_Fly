"""Make Comics Fly — Configuration"""

import os
import json

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(SCRIPT_DIR, "comics.db")
CONFIG_FILE = os.path.join(SCRIPT_DIR, "settings.json")

DEFAULTS = {
    "top_n": 50,
    "platforms": ["hongguo_comic", "hongguo_comic_hot"],
    "rank_surge_threshold": 5,
    "new_entry_days": 30,
    "report_max_items": 20,
    "report_language": "zh",
    "notify_channels": [],
    "channel_config": {},
}


def load_settings():
    settings = DEFAULTS.copy()
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                user = json.load(f)
            settings.update(user)
        except Exception as e:
            print(f"⚠️ Failed to load {CONFIG_FILE}: {e}")
    return settings


def save_settings(settings):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)


def get_setting(key, default=None):
    return load_settings().get(key, default)


_settings = load_settings()
TOP_N = _settings["top_n"]
RANK_SURGE_THRESHOLD = _settings["rank_surge_threshold"]
NEW_ENTRY_DAYS = _settings["new_entry_days"]
REPORT_MAX_ITEMS = _settings["report_max_items"]
