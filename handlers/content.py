from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from bot.config import load_config
from bot.runtime import runtime
from handlers.common import delete_incoming, replace_message
from handlers.keyboards import CallbackData, content_moderation_keyboard


router = Router()


@router.message(F.photo)
async def handle_photo(message: Message) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    db = runtime.db
    config = load_config()
    photo = message.photo[-1]
    content_id = db.add_content(
        user_id=message.from_user.id,
        unique_id=photo.file_unique_id,
        file_id=photo.file_id,
        content_type="photo",
    )
    await delete_incoming(message.bot, message.chat.id, message.message_id)
    if content_id is None:
        await replace_message(message.bot, message.from_user.id, "Контент уже загружен ранее.")
        return
    await message.bot.send_photo(
        chat_id=config.group_id,
        photo=photo.file_id,
        caption=f"Контент от {message.from_user.id}",
        reply_markup=content_moderation_keyboard(content_id, message.from_user.id),
    )
    await replace_message(message.bot, message.from_user.id, "Контент отправлен на модерацию.")


@router.message(F.video)
async def handle_video(message: Message) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    db = runtime.db
    config = load_config()
    video = message.video
    content_id = db.add_content(
        user_id=message.from_user.id,
        unique_id=video.file_unique_id,
        file_id=video.file_id,
        content_type="video",
    )
    await delete_incoming(message.bot, message.chat.id, message.message_id)
    if content_id is None:
        await replace_message(message.bot, message.from_user.id, "Контент уже загружен ранее.")
        return
    await message.bot.send_video(
        chat_id=config.group_id,
        video=video.file_id,
        caption=f"Контент от {message.from_user.id}",
        reply_markup=content_moderation_keyboard(content_id, message.from_user.id),
    )
    await replace_message(message.bot, message.from_user.id, "Контент отправлен на модерацию.")


@router.message(F.text)
async def handle_suggestion(message: Message) -> None:
    if message.text.startswith("/"):
        return
    config = load_config()
    await delete_incoming(message.bot, message.chat.id, message.message_id)
    await message.bot.send_message(
        chat_id=config.group_id,
        text=f"Предложение от {message.from_user.id}:\n{message.text}",
    )
    await replace_message(message.bot, message.from_user.id, "Предложение отправлено на модерацию.")


@router.callback_query(F.data.startswith(f"{CallbackData.CONTENT_APPROVE}:"))
async def handle_content_approve(callback: CallbackQuery) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    db = runtime.db
    _, content_id, user_id = callback.data.split(":")
    db.set_content_status(int(content_id), "approved")
    new_balance = db.update_balance(int(user_id), 5)
    await callback.message.edit_caption(
        caption=f"Контент принят. Начислено 5 💎. Баланс: {new_balance} 💎"
    )
    await callback.answer("Начислено")


@router.callback_query(F.data.startswith(f"{CallbackData.CONTENT_REJECT}:"))
async def handle_content_reject(callback: CallbackQuery) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    db = runtime.db
    _, content_id, _user_id = callback.data.split(":")
    db.set_content_status(int(content_id), "rejected")
    if callback.message.caption:
        await callback.message.edit_caption(caption="Контент отклонен.")
    else:
        await callback.message.edit_text("Контент отклонен.")
    await callback.answer("Отклонено")
