from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.config import load_config
from bot.runtime import ensure_runtime
from handlers.keyboards import (
    CallbackData,
    admin_keyboard,
    back_keyboard,
    back_to_menu_keyboard,
    category_keyboard,
    category_locked_keyboard,
    insufficient_keyboard,
    main_menu_keyboard,
    payment_keyboard,
    premium_keyboard,
    profile_keyboard,
    referral_keyboard,
    topup_keyboard,
)
from handlers.texts import (
    admin_text,
    category_text,
    insufficient_text,
    main_menu_text,
    payment_text,
    premium_text,
    profile_text,
    referral_text,
    topup_text,
    format_timedelta,
    premium_required_text,
)


router = Router()


async def _render_main_menu(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    config = load_config()
    profile = db.get_profile(callback.from_user.id)
    is_admin = callback.from_user.id in config.admin_ids
    await callback.message.edit_text(
        main_menu_text(profile.language, profile.first_name or callback.from_user.first_name or "Friend"),
        reply_markup=main_menu_keyboard(profile.language, is_admin),
    )


async def _send_main_menu(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    config = load_config()
    profile = db.get_profile(callback.from_user.id)
    is_admin = callback.from_user.id in config.admin_ids
    await callback.bot.send_message(
        chat_id=callback.from_user.id,
        text=main_menu_text(profile.language, profile.first_name or callback.from_user.first_name or "Friend"),
        reply_markup=main_menu_keyboard(profile.language, is_admin),
    )


@router.callback_query(F.data == CallbackData.BACK)
async def handle_back(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    runtime.state.awaiting_submission.pop(callback.from_user.id, None)
    runtime.state.awaiting_broadcast.pop(callback.from_user.id, None)
    await _render_main_menu(callback)
    await callback.answer()


@router.callback_query(F.data == CallbackData.CONTENT_BACK)
async def handle_content_back(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    runtime.state.awaiting_submission.pop(callback.from_user.id, None)
    runtime.state.awaiting_broadcast.pop(callback.from_user.id, None)
    await _send_main_menu(callback)
    await callback.answer()


@router.callback_query(F.data == CallbackData.BACK_MENU)
async def handle_back_menu(callback: CallbackQuery) -> None:
    await _render_main_menu(callback)
    await callback.answer()


@router.callback_query(F.data == CallbackData.PROFILE)
async def handle_profile(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    profile = runtime.db.get_profile(callback.from_user.id)
    text = profile_text(
        profile.language,
        profile.first_name or callback.from_user.first_name or "Friend",
        profile.user_id,
        profile.balance,
        profile.is_premium,
        profile.premium_until,
        profile.ref_count,
        profile.ref_earned,
    )
    await callback.message.edit_text(
        text,
        reply_markup=profile_keyboard(profile.language),
    )
    await callback.answer()


@router.callback_query(F.data == CallbackData.TOPUP)
async def handle_topup(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    language = db.get_language(callback.from_user.id)
    balance = db.get_balance(callback.from_user.id)
    text = topup_text(language, balance)
    await callback.message.edit_text(text, reply_markup=topup_keyboard(language))
    await callback.answer()


@router.callback_query(F.data == CallbackData.PREMIUM)
async def handle_premium(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    config = load_config()
    language = db.get_language(callback.from_user.id)
    text = premium_text(language)
    await callback.message.edit_text(
        text,
        reply_markup=premium_keyboard(language, config.premium_days),
    )
    await callback.answer()


@router.callback_query(F.data == CallbackData.REFERRAL)
async def handle_referral(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    language = db.get_language(callback.from_user.id)
    link = f"https://t.me/{callback.bot.username}?start={callback.from_user.id}"
    text = referral_text(language, link)
    profile = db.get_profile(callback.from_user.id)
    await callback.message.edit_text(text, reply_markup=referral_keyboard(language, profile.ref_notify))
    await callback.answer()


@router.callback_query(F.data == CallbackData.BONUS)
async def handle_bonus(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    db.ensure_user(callback.from_user.id, callback.from_user.first_name)
    language = db.get_language(callback.from_user.id)
    status = db.get_bonus_status(callback.from_user.id)
    if not status.can_claim:
        time_left = format_timedelta(status.remaining_seconds, language)
        if language == "en":
            message = f"Already claimed. Time left: {time_left}."
        else:
            message = f"Вы уже забрали бонус. Осталось: {time_left}."
        await callback.answer(message, show_alert=True)
        return
    new_balance = db.claim_bonus(callback.from_user.id, 20)
    message = f"+20 💎" if language == "en" else "Начислено +20 💎"
    await callback.answer(message, show_alert=True)
    profile = db.get_profile(callback.from_user.id)
    await callback.message.edit_text(
        profile_text(
            profile.language,
            profile.first_name or callback.from_user.first_name or "Friend",
            profile.user_id,
            new_balance,
            profile.is_premium,
            profile.premium_until,
            profile.ref_count,
            profile.ref_earned,
        ),
        reply_markup=profile_keyboard(profile.language),
    )


@router.callback_query(F.data == CallbackData.SUGGEST)
async def handle_suggest(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    language = db.get_language(callback.from_user.id)
    runtime.state.awaiting_submission[callback.from_user.id] = True
    from handlers.texts import suggest_text

    await callback.message.edit_text(suggest_text(language), reply_markup=back_keyboard(language))
    await callback.answer()


@router.callback_query(F.data == CallbackData.ADMIN)
async def handle_admin(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    if callback.from_user.id not in load_config().admin_ids:
        await callback.answer("Недостаточно прав", show_alert=True)
        return
    db = runtime.db
    language = db.get_language(callback.from_user.id)
    text = admin_text(language, db.count_users(), db.count_premium_users(), db.count_content())
    await callback.message.edit_text(text, reply_markup=admin_keyboard(language))
    await callback.answer()


@router.callback_query(F.data == CallbackData.REF_NOTIFY)
async def handle_ref_notify(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    enabled = db.toggle_ref_notify(callback.from_user.id)
    await callback.answer("✅")
    profile = db.get_profile(callback.from_user.id)
    await callback.message.edit_text(
        referral_text(profile.language, f"https://t.me/{callback.bot.username}?start={callback.from_user.id}"),
        reply_markup=referral_keyboard(profile.language, enabled),
    )


@router.callback_query(F.data == CallbackData.LANGUAGE_TOGGLE)
async def handle_language_toggle(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    profile = db.get_profile(callback.from_user.id)
    new_language = "en" if profile.language == "ru" else "ru"
    db.set_language(callback.from_user.id, new_language)
    await callback.answer("✅")
    updated = db.get_profile(callback.from_user.id)
    await callback.message.edit_text(
        profile_text(
            updated.language,
            updated.first_name or callback.from_user.first_name or "Friend",
            updated.user_id,
            updated.balance,
            updated.is_premium,
            updated.premium_until,
            updated.ref_count,
            updated.ref_earned,
        ),
        reply_markup=profile_keyboard(updated.language),
    )


@router.callback_query(F.data.startswith(f"{CallbackData.TOPUP_AMOUNT}:"))
async def handle_topup_amount(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    config = load_config()
    language = db.get_language(callback.from_user.id)
    amount = int(callback.data.split(":", maxsplit=1)[1])
    rub_price = config.topup_prices.get(amount, amount)
    await callback.message.edit_text(
        payment_text(language, amount, rub_price),
        reply_markup=payment_keyboard(language, amount),
    )
    await callback.answer()


@router.callback_query(F.data.startswith(f"{CallbackData.TOPUP_PAY}:"))
async def handle_topup_pay(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    language = runtime.db.get_language(callback.from_user.id)
    message = "Payment flow is not configured." if language == "en" else "Оплата пока не настроена."
    await callback.answer(message, show_alert=True)


@router.callback_query(F.data.startswith(f"{CallbackData.PREMIUM_BUY}:"))
async def handle_premium_buy(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    language = db.get_language(callback.from_user.id)
    days = int(callback.data.split(":")[1])
    cost = 0
    if db.get_balance(callback.from_user.id) < cost:
        await callback.message.edit_text(
            insufficient_text(language),
            reply_markup=insufficient_keyboard(language),
        )
        await callback.answer()
        return
    db.update_balance(callback.from_user.id, -cost)
    until = db.set_premium(callback.from_user.id, days)
    message = (
        f"✅ Premium until {until}" if language == "en" else f"✅ Premium до {until}"
    )
    await callback.message.edit_text(message, reply_markup=back_keyboard(language))
    await callback.answer()


@router.callback_query(F.data == CallbackData.CATEGORY)
async def handle_category(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    db = runtime.db
    profile = db.get_profile(callback.from_user.id)
    if not profile.is_premium:
        await callback.message.edit_text(
            premium_required_text(profile.language),
            reply_markup=category_locked_keyboard(profile.language),
        )
        await callback.answer()
        return
    config = load_config()
    selected_category = runtime.state.selected_category.get(callback.from_user.id)
    selected_name = config.categories.get(selected_category) if selected_category else None
    await callback.message.edit_text(
        category_text(profile.language, False, selected_name),
        reply_markup=category_keyboard(profile.language, config.categories, selected_category),
    )
    await callback.answer()


@router.callback_query(F.data.startswith(f"{CallbackData.CATEGORY_SELECT}:"))
async def handle_category_select(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    config = load_config()
    category_id = int(callback.data.split(":")[1])
    runtime.state.selected_category[callback.from_user.id] = category_id
    language = runtime.db.get_language(callback.from_user.id)
    await callback.message.edit_text(
        category_text(language, True, config.categories.get(category_id)),
        reply_markup=category_keyboard(language, config.categories, category_id),
    )
    await callback.answer()


@router.callback_query(F.data == CallbackData.CATEGORY_RESET)
async def handle_category_reset(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    config = load_config()
    runtime.state.selected_category.pop(callback.from_user.id, None)
    language = runtime.db.get_language(callback.from_user.id)
    await callback.message.edit_text(
        category_text(language, False),
        reply_markup=category_keyboard(language, config.categories, None),
    )
    await callback.answer()


@router.callback_query(F.data == CallbackData.ADMIN_BROADCAST)
async def handle_admin_broadcast(callback: CallbackQuery) -> None:
    runtime = ensure_runtime()
    if callback.from_user.id not in load_config().admin_ids:
        await callback.answer("Недостаточно прав", show_alert=True)
        return
    db = runtime.db
    language = db.get_language(callback.from_user.id)
    runtime.state.awaiting_broadcast[callback.from_user.id] = True
    from handlers.texts import broadcast_prompt

    await callback.message.edit_text(broadcast_prompt(language), reply_markup=back_keyboard(language))
    await callback.answer()
