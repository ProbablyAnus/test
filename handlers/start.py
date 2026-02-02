from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message

from bot.config import load_config
from bot.runtime import runtime
from handlers.common import delete_incoming, replace_message
from handlers.keyboards import CallbackData, language_keyboard, main_menu_keyboard
from handlers.texts import main_menu_text, start_text


router = Router()


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    db = runtime.db
    db.ensure_user(message.from_user.id, message.from_user.first_name)
    payload = message.text.split(maxsplit=1)
    if len(payload) > 1 and payload[1].isdigit():
        referrer_id = int(payload[1])
        if referrer_id != message.from_user.id:
            runtime.state.pending_referrer[message.from_user.id] = referrer_id
    await delete_incoming(message.bot, message.chat.id, message.message_id)
    await replace_message(
        message.bot,
        message.from_user.id,
        start_text(),
        reply_markup=language_keyboard(),
    )


@router.callback_query(F.data.startswith(f"{CallbackData.LANG}:"))
async def handle_language(callback: CallbackQuery) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    db = runtime.db
    language = callback.data.split(":", maxsplit=1)[1]
    db.set_language(callback.from_user.id, language)
    config = load_config()
    is_admin = callback.from_user.id in config.admin_ids
    referrer_id = runtime.state.pending_referrer.pop(callback.from_user.id, None)
    if referrer_id:
        was_added = db.add_referral(referrer_id, callback.from_user.id, reward=12)
        if was_added:
            ref_profile = db.get_profile(referrer_id)
            if ref_profile.ref_notify:
                await replace_message(
                    callback.bot,
                    referrer_id,
                    main_menu_text(ref_profile.language, ref_profile.first_name or "Friend"),
                    reply_markup=main_menu_keyboard(ref_profile.language, referrer_id in config.admin_ids),
                )
    await callback.message.edit_text(
        main_menu_text(language, callback.from_user.first_name or "Friend"),
        reply_markup=main_menu_keyboard(language, is_admin),
    )
    await callback.answer()
