"""Local HDMI settings. No dependency on an environment manager."""
from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class Settings:
    wake_hour: int = 9
    sleep_hour: int = 21
    interval_seconds: int = 60
    model: str = '1.5'
    enabled: bool = False
    search_interval_minutes: int = 30
    name: str = ''


def load_settings(path=Path(__file__).resolve().parents[1] / 'config.toml'):
    if path.is_symlink():
        raise ValueError('config.toml')
    try:
        with path.open('rb') as f:
            raw = tomllib.load(f)
    except FileNotFoundError:
        return Settings()
    sections = {
        'display': {'wake_hour', 'sleep_hour', 'interval_seconds'},
        'llm': {'model'}, 'web': {'enabled', 'search_interval_minutes'},
        'character': {'name'},
    }
    values = {}
    for section, table in raw.items():
        if (section not in sections or not isinstance(table, dict)
                or not table.keys() <= sections[section]):
            raise ValueError('unknown setting')
        for key, value in table.items():
            if type(value) is not type(getattr(Settings, key)):
                raise ValueError('invalid setting type')
            values[key] = value
    s = Settings(**values)
    if not (0 <= s.wake_hour < s.sleep_hour <= 24
            and 5 <= s.interval_seconds <= 86400
            and s.model in ('0.5', '1.5')
            and 30 <= s.search_interval_minutes <= 1440
            and len(s.name) <= 24 and s.name.isprintable()):
        raise ValueError('invalid setting value')
    return s
