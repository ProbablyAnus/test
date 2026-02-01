import os
from dataclasses import dataclass


def _parse_admin_ids(raw: str) -> list[int]:
    if not raw:
        return []
    return [int(item.strip()) for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class BotConfig:
    token: str
    group_id: int
    admin_ids: list[int]



def load_config() -> BotConfig:
    token = os.environ.get("BOT_TOKEN", "")
    group_id = int(os.environ.get("GROUP_ID", "0"))
    admin_ids = _parse_admin_ids(os.environ.get("ADMIN_IDS", ""))
    return BotConfig(token=token, group_id=group_id, admin_ids=admin_ids)
