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
    categories: dict[int, str]
    topup_prices: dict[int, int]
    premium_days: list[int]


def _parse_categories(raw: str) -> dict[int, str]:
    if not raw:
        return {}
    items: dict[int, str] = {}
    for chunk in raw.split(","):
        if ":" not in chunk:
            continue
        raw_id, name = chunk.split(":", maxsplit=1)
        raw_id = raw_id.strip()
        name = name.strip()
        if not raw_id or not name:
            continue
        items[int(raw_id)] = name
    return items


def _parse_prices(raw: str) -> dict[int, int]:
    if not raw:
        return {}
    items: dict[int, int] = {}
    for chunk in raw.split(","):
        if ":" not in chunk:
            continue
        amount_raw, price_raw = chunk.split(":", maxsplit=1)
        amount_raw = amount_raw.strip()
        price_raw = price_raw.strip()
        if not amount_raw or not price_raw:
            continue
        items[int(amount_raw)] = int(price_raw)
    return items


def _parse_premium_days(raw: str) -> list[int]:
    if not raw:
        return [7, 14, 30]
    return [int(item.strip()) for item in raw.split(",") if item.strip()]



def load_config() -> BotConfig:
    token = os.environ.get("BOT_TOKEN", "")
    group_id = int(os.environ.get("GROUP_ID", "0"))
    admin_ids = _parse_admin_ids(os.environ.get("ADMIN_IDS", ""))
    categories = _parse_categories(os.environ.get("CATEGORIES", "1:Soft,2:Classic,3:Premium"))
    topup_prices = _parse_prices(
        os.environ.get(
            "TOPUP_PRICES",
            "100:199,250:399,500:699,1000:1299,2500:2999,5000:5499,10000:9999",
        )
    )
    premium_days = _parse_premium_days(os.environ.get("PREMIUM_DAYS", "7,14,30"))
    return BotConfig(
        token=token,
        group_id=group_id,
        admin_ids=admin_ids,
        categories=categories,
        topup_prices=topup_prices,
        premium_days=premium_days,
    )
