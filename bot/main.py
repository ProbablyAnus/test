import asyncio
import logging
import sys
from pathlib import Path

from aiogram import Bot, Dispatcher

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from bot.config import load_config
from bot.runtime import init_runtime
from db import Database
from handlers import content, menu, start
from handlers.state import MessageState


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    if not config.token:
        raise RuntimeError("BOT_TOKEN is not configured")

    db = Database()
    db.init()
    state = MessageState()
    init_runtime(db, state)

    bot = Bot(token=config.token)
    dp = Dispatcher()
    dp.include_router(start.router)
    dp.include_router(menu.router)
    dp.include_router(content.router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
