import os
from pathlib import Path


def env(n, d=""):
    return (os.getenv(n) or d).strip()


def env_int(n, d):
    try:
        return int(env(n, str(d)))
    except ValueError:
        return d


class Settings:
    daily_limit = env_int("DAILY_POINTS_LIMIT", 100)
    point_cost = env_int("POINT_COST", 2)
    tz_hours = env_int("TZ_OFFSET_HOURS", 3)  # Sanaa = UTC+3
    data_dir = Path(env("DATA_DIR", "data"))
    supabase_url = env("SUPABASE_URL").rstrip("/")
    supabase_key = env("SUPABASE_KEY")


settings = Settings()
