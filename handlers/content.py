from __future__ import annotations

import asyncio

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from bot.config import load_config
from bot.runtime import ensure_runtime
from handlers.common import delete_incoming, replace_message
from handlers.keyboards import (
    CallbackData,
    back_keyboard,
    back_to_menu_keyboard,
    content_moderation_keyboard,
    content_nav_keyboard,
    insufficient_keyboard,
)
from handlers.texts import (
    content_unavailable_text,
    insufficient_text,
    suggest_duplicate_text,
    suggest_rejected_text,
    suggest_uploaded_text,
)


router = Router()


async def _delete_media_later(bot, chat_id: int, message_id: int, delay: int = 300) -> None:
    await asyncio.sleep(delay)
    try:
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        return


async def _send_content(callback: CallbackQuery, content_type: str) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    config = load_config()
    profile = db.get_profile(callback.from_user.id)
    cost = 0 if profile.is_premium else 1 if content_type == "photo" else 2
    if cost and profile.balance < cost:
        await callback.message.edit_text(
            insufficient_text(profile.language),
            reply_markup=insufficient_keyboard(profile.language),
        )
        await callback.answer()
        return
    if not config.group_id:
        await callback.message.edit_text(
            content_unavailable_text(profile.language),
            reply_markup=back_to_menu_keyboard(profile.language),
        )
        await callback.answer()
        return
    category_id = runtime.state.selected_category.get(callback.from_user.id)
    content = db.get_random_content_for_user(
        callback.from_user.id,
        content_type,
        category_id,
        config.group_id,
    )
    if not content and category_id is not None:
        content = db.get_random_content_for_user(
            callback.from_user.id,
            content_type,
            None,
            config.group_id,
        )
    if not content and config.group_id:
        content = db.get_random_content_for_user(
            callback.from_user.id,
            content_type,
            category_id,
            None,
        )
    if not content and category_id is not None and config.group_id:
        content = db.get_random_content_for_user(
            callback.from_user.id,
            content_type,
            None,
            None,
        )
    if not content:
        await callback.message.edit_text(
            content_unavailable_text(profile.language),
            reply_markup=back_to_menu_keyboard(profile.language),
        )
        await callback.answer()
        return
    if cost:
        db.update_balance(callback.from_user.id, -cost)
    sent = await callback.bot.copy_message(
        chat_id=callback.from_user.id,
        from_chat_id=config.group_id,
        message_id=content["message_id"],
        reply_markup=content_nav_keyboard(profile.language, content_type),
    )
    db.add_content_view(
        callback.from_user.id,
        content["id"],
        content_type,
        category_id,
    )
    if not profile.is_premium:
        asyncio.create_task(
            _delete_media_later(callback.bot, callback.from_user.id, sent.message_id)
        )
    await callback.answer()


async def _send_submission_notice(message: Message, text: str) -> None:
    runtime = ensure_runtime()
    if not hasattr(runtime.state, "last_submission_notice"):
        runtime.state.last_submission_notice = {}
    last_notice_id = runtime.state.last_submission_notice.get(message.from_user.id)
    if last_notice_id:
        try:
            await message.bot.delete_message(chat_id=message.from_user.id, message_id=last_notice_id)
        except Exception:
            pass
    sent = await message.bot.send_message(
        chat_id=message.from_user.id,
        text=text,
        reply_markup=back_keyboard(runtime.db.get_language(message.from_user.id)),
    )
    runtime.state.last_submission_notice[message.from_user.id] = sent.message_id


@router.callback_query(F.data == CallbackData.PHOTO)
async def handle_photo_request(callback: CallbackQuery) -> None:
    await _send_content(callback, "photo")


@router.callback_query(F.data == CallbackData.VIDEO)
async def handle_video_request(callback: CallbackQuery) -> None:
    await _send_content(callback, "video")


@router.message(F.photo)
async def handle_photo(message: Message) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    config = load_config()
    photo = message.photo[-1]
    await delete_incoming(message.bot, message.chat.id, message.message_id)
    if not runtime.state.awaiting_submission.get(message.from_user.id):
        return
    if not config.group_id:
        runtime.state.awaiting_submission[message.from_user.id] = False
        await replace_message(
            message.bot,
            message.from_user.id,
            "❌ Модерационный чат не настроен. Попробуйте позже или обратитесь к администратору.",
            reply_markup=back_to_menu_keyboard(db.get_language(message.from_user.id)),
        )
        return
    language = db.get_language(message.from_user.id)
    if db.has_content_hash(photo.file_unique_id):
        runtime.state.awaiting_submission[message.from_user.id] = False
        await replace_message(
            message.bot,
            message.from_user.id,
            suggest_duplicate_text(language),
            reply_markup=back_keyboard(language),
        )
        return
    submission_id = db.add_submission(
        user_id=message.from_user.id,
        content_type="photo",
        file_id=photo.file_id,
        unique_hash=photo.file_unique_id,
    )
    if submission_id is None:
        runtime.state.awaiting_submission[message.from_user.id] = False
        await replace_message(
            message.bot,
            message.from_user.id,
            suggest_rejected_text(language),
            reply_markup=back_keyboard(language),
        )
        return
    sent = await message.bot.send_photo(
        chat_id=config.group_id,
        photo=photo.file_id,
        caption=f"ID: {message.from_user.id}\nТип: photo",
        reply_markup=content_moderation_keyboard(submission_id, message.from_user.id, "photo"),
    )
    db.add_content(
        content_type="photo",
        message_id=sent.message_id,
        unique_hash=photo.file_unique_id,
        group_id=config.group_id,
    )
    runtime.state.awaiting_submission[message.from_user.id] = False
    count = db.count_user_submissions(message.from_user.id)
    await _send_submission_notice(message, suggest_uploaded_text(language, count))


@router.message(F.video)
async def handle_video(message: Message) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    config = load_config()
    video = message.video
    await delete_incoming(message.bot, message.chat.id, message.message_id)
    if not runtime.state.awaiting_submission.get(message.from_user.id):
        return
    if not config.group_id:
        runtime.state.awaiting_submission[message.from_user.id] = False
        await replace_message(
            message.bot,
            message.from_user.id,
            "❌ Модерационный чат не настроен. Попробуйте позже или обратитесь к администратору.",
            reply_markup=back_to_menu_keyboard(db.get_language(message.from_user.id)),
        )
        return
    language = db.get_language(message.from_user.id)
    if db.has_content_hash(video.file_unique_id):
        runtime.state.awaiting_submission[message.from_user.id] = False
        await replace_message(
            message.bot,
            message.from_user.id,
            suggest_duplicate_text(language),
            reply_markup=back_keyboard(language),
        )
        return
    if video.duration < 30:
        await replace_message(
            message.bot,
            message.from_user.id,
            suggest_rejected_text(language),
            reply_markup=back_keyboard(language),
        )
        runtime.state.awaiting_submission[message.from_user.id] = False
        return
    submission_id = db.add_submission(
        user_id=message.from_user.id,
        content_type="video",
        file_id=video.file_id,
        unique_hash=video.file_unique_id,
    )
    if submission_id is None:
        runtime.state.awaiting_submission[message.from_user.id] = False
        await replace_message(
            message.bot,
            message.from_user.id,
            suggest_rejected_text(language),
            reply_markup=back_keyboard(language),
        )
        return
    sent = await message.bot.send_video(
        chat_id=config.group_id,
        video=video.file_id,
        caption=f"ID: {message.from_user.id}\nТип: video",
        reply_markup=content_moderation_keyboard(submission_id, message.from_user.id, "video"),
    )
    db.add_content(
        content_type="video",
        message_id=sent.message_id,
        unique_hash=video.file_unique_id,
        group_id=config.group_id,
    )
    runtime.state.awaiting_submission[message.from_user.id] = False
    count = db.count_user_submissions(message.from_user.id)
    await _send_submission_notice(message, suggest_uploaded_text(language, count))


@router.message(F.text)
async def handle_text(message: Message) -> None:
    runtime = ensure_runtime()
    config = load_config()
    if message.text.startswith("/"):
        await delete_incoming(message.bot, message.chat.id, message.message_id)
        return
    await delete_incoming(message.bot, message.chat.id, message.message_id)
    if runtime.state.awaiting_broadcast.get(message.from_user.id):
        runtime.state.awaiting_broadcast[message.from_user.id] = False
        if message.from_user.id not in config.admin_ids:
            return
        sent = 0
        for user_id in runtime.db.list_users():
            try:
                await message.bot.send_message(chat_id=user_id, text=message.text)
                sent += 1
            except Exception:
                continue
        await replace_message(
            message.bot,
            message.from_user.id,
            f"✅ Sent: {sent}",
            reply_markup=back_to_menu_keyboard(runtime.db.get_language(message.from_user.id)),
        )
        return
    if runtime.state.awaiting_submission.get(message.from_user.id):
        language = runtime.db.get_language(message.from_user.id)
        await replace_message(
            message.bot,
            message.from_user.id,
            suggest_rejected_text(language),
            reply_markup=back_to_menu_keyboard(language),
        )
        runtime.state.awaiting_submission[message.from_user.id] = False


@router.callback_query(F.data.startswith(f"{CallbackData.CONTENT_APPROVE}:"))
async def handle_content_approve(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    if callback.from_user.id not in load_config().admin_ids:
        await callback.answer("Недостаточно прав", show_alert=True)
        return
    config = load_config()
    db = runtime.db
    _, submission_id, user_id, content_type = callback.data.split(":")
    reward = 1 if content_type == "photo" else 3
    db.set_submission_status(int(submission_id), "approved")
    new_balance = db.update_balance(int(user_id), reward)
    if callback.message.photo:
        db.add_content(
            content_type,
            callback.message.message_id,
            callback.message.photo[-1].file_unique_id,
            config.group_id,
        )
    if callback.message.video:
        db.add_content(
            content_type,
            callback.message.message_id,
            callback.message.video.file_unique_id,
            config.group_id,
        )
    status_text = f"Контент принят. Начислено {reward} 💎. Баланс: {new_balance} 💎"
    if callback.message.photo or callback.message.video:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.bot.send_message(
            chat_id=callback.message.chat.id,
            text=status_text,
            reply_to_message_id=callback.message.message_id,
        )
    else:
        await callback.message.edit_text(status_text)
    await callback.bot.send_message(
        chat_id=int(user_id),
        text=status_text,
        reply_markup=back_to_menu_keyboard(db.get_language(int(user_id))),
    )
    await callback.answer("Начислено")


@router.callback_query(F.data.startswith(f"{CallbackData.CONTENT_REJECT}:"))
async def handle_content_reject(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    if callback.from_user.id not in load_config().admin_ids:
        await callback.answer("Недостаточно прав", show_alert=True)
        return
    db = runtime.db
    _, submission_id, _user_id = callback.data.split(":")
    db.set_submission_status(int(submission_id), "rejected")
    if callback.message.caption:
        await callback.message.edit_caption(caption="Контент отклонен.")
    else:
        await callback.message.edit_text("Контент отклонен.")
    await callback.answer("Отклонено")
