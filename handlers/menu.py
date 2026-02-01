from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.config import load_config
from bot.runtime import runtime
from handlers.keyboards import CallbackData, back_keyboard, main_menu_keyboard


router = Router()


@router.callback_query(F.data == CallbackData.BACK)
async def handle_back(callback: CallbackQuery) -> None:
    config = load_config()
    is_admin = callback.from_user.id in config.admin_ids
    await callback.message.edit_text("Главное меню:", reply_markup=main_menu_keyboard(is_admin))
    await callback.answer()


@router.callback_query(F.data == CallbackData.PROFILE)
async def handle_profile(callback: CallbackQuery) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    profile = runtime.db.get_profile(callback.from_user.id)
    premium_text = profile.premium_until or "нет"
    text = (
        f"Профиль\n\n"
        f"Баланс: {profile.balance} 💎\n"
        f"Премиум до: {premium_text}\n"
        f"Рефералов: {profile.referrals}"
    )
    await callback.message.edit_text(text, reply_markup=back_keyboard())
    await callback.answer()


@router.callback_query(F.data == CallbackData.TOPUP)
async def handle_topup(callback: CallbackQuery) -> None:
    text = "Пополнение: напишите админу или используйте доступные способы оплаты."
    await callback.message.edit_text(text, reply_markup=back_keyboard())
    await callback.answer()


@router.callback_query(F.data == CallbackData.PREMIUM)
async def handle_premium(callback: CallbackQuery) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    db = runtime.db
    cost = 100
    if db.get_balance(callback.from_user.id) < cost:
        text = f"Недостаточно 💎. Нужно {cost} 💎 для премиума на 30 дней."
        await callback.message.edit_text(text, reply_markup=back_keyboard())
        await callback.answer()
        return
    db.update_balance(callback.from_user.id, -cost)
    until = db.extend_premium(callback.from_user.id, 30)
    text = f"Премиум активирован до {until}."
    await callback.message.edit_text(text, reply_markup=back_keyboard())
    await callback.answer()


@router.callback_query(F.data == CallbackData.REFERRAL)
async def handle_referral(callback: CallbackQuery) -> None:
    link = f"https://t.me/{callback.bot.username}?start={callback.from_user.id}"
    text = f"Реферальная ссылка:\n{link}\nЗа приглашенного друга: +10 💎"
    await callback.message.edit_text(text, reply_markup=back_keyboard())
    await callback.answer()


@router.callback_query(F.data == CallbackData.BONUS)
async def handle_bonus(callback: CallbackQuery) -> None:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    db = runtime.db
    if not db.can_claim_bonus(callback.from_user.id):
        text = "Ежедневный бонус уже получен. Попробуйте завтра."
        await callback.message.edit_text(text, reply_markup=back_keyboard())
        await callback.answer()
        return
    new_balance = db.claim_bonus(callback.from_user.id, 5)
    text = f"Бонус начислен! Баланс: {new_balance} 💎"
    await callback.message.edit_text(text, reply_markup=back_keyboard())
    await callback.answer()


@router.callback_query(F.data == CallbackData.CONTENT)
async def handle_content(callback: CallbackQuery) -> None:
    text = "Отправьте фото или видео для публикации."
    await callback.message.edit_text(text, reply_markup=back_keyboard())
    await callback.answer()


@router.callback_query(F.data == CallbackData.SUGGEST)
async def handle_suggest(callback: CallbackQuery) -> None:
    text = "Отправьте предложение в виде текста, фото или видео."
    await callback.message.edit_text(text, reply_markup=back_keyboard())
    await callback.answer()


@router.callback_query(F.data == CallbackData.ADMIN)
async def handle_admin(callback: CallbackQuery) -> None:
    text = "Админка: модерация контента доступна в группе."
    await callback.message.edit_text(text, reply_markup=back_keyboard())
    await callback.answer()
