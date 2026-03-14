# slug_helpers.py
import time
from datetime import datetime, timezone, timedelta
from config import COIN_FULL_NAMES, ET_OFFSET_SECONDS

def get_5m_slug(coin, unix_ts=None):
    ts = int(time.time() // 300) * 300 if unix_ts is None else int(unix_ts // 300) * 300
    return f"{coin.lower()}-updown-5m-{ts}"

def get_15m_slug(coin, unix_ts=None):
    ts = int(time.time() // 900) * 900 if unix_ts is None else int(unix_ts // 900) * 900
    return f"{coin.lower()}-updown-15m-{ts}"

def get_4h_slug(coin, unix_ts=None):
    ts = time.time() if unix_ts is None else unix_ts
    et_epoch = ts - ET_OFFSET_SECONDS
    floored_et = int(et_epoch // 14400) * 14400
    floored_utc = floored_et + ET_OFFSET_SECONDS
    return f"{coin.lower()}-updown-4h-{int(floored_utc)}"

def get_hourly_slug(coin, dt=None):
    et = (datetime.now(timezone.utc) - timedelta(hours=5)) if dt is None else dt
    full_name = COIN_FULL_NAMES[coin.lower()]
    month_name = et.strftime('%B').lower()
    day = et.day
    hour_12 = et.hour % 12 or 12
    ampm = 'am' if et.hour < 12 else 'pm'
    return f"{full_name}-up-or-down-{month_name}-{day}-{hour_12}{ampm}-et"

def get_daily_slug(coin, dt=None):
    et = (datetime.now(timezone.utc) - timedelta(hours=5)) if dt is None else dt
    full_name = COIN_FULL_NAMES[coin.lower()]
    month_name = et.strftime('%B').lower()
    day = et.day
    return f"{full_name}-up-or-down-on-{month_name}-{day}"