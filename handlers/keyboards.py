from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


class CallbackData:
    LANG = "lang"
    MENU = "menu"
    PROFILE = "profile"
    TOPUP = "topup"
    PREMIUM = "premium"
    REFERRAL = "referral"
    BONUS = "bonus"
    CONTENT = "content"
    SUGGEST = "suggest"
    ADMIN = "admin"
    CONTENT_APPROVE = "content_approve"
    CONTENT_REJECT = "content_reject"
    BACK = "back"



def language_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Русский", callback_data=f"{CallbackData.LANG}:ru"),
        InlineKeyboardButton(text="English", callback_data=f"{CallbackData.LANG}:en"),
    )
    return builder.as_markup()



def main_menu_keyboard(is_admin: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Профиль", callback_data=CallbackData.PROFILE),
        InlineKeyboardButton(text="Пополнить", callback_data=CallbackData.TOPUP),
    )
    builder.row(
        InlineKeyboardButton(text="Премиум", callback_data=CallbackData.PREMIUM),
        InlineKeyboardButton(text="Рефералка", callback_data=CallbackData.REFERRAL),
    )
    builder.row(
        InlineKeyboardButton(text="Бонус", callback_data=CallbackData.BONUS),
        InlineKeyboardButton(text="Фото/Видео", callback_data=CallbackData.CONTENT),
    )
    builder.row(
        InlineKeyboardButton(text="Предложка", callback_data=CallbackData.SUGGEST),
    )
    if is_admin:
        builder.row(
            InlineKeyboardButton(text="Админка", callback_data=CallbackData.ADMIN),
        )
    return builder.as_markup()



def back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Назад", callback_data=CallbackData.BACK)]]
    )



def content_moderation_keyboard(content_id: int, user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Начислить 💎",
                    callback_data=f"{CallbackData.CONTENT_APPROVE}:{content_id}:{user_id}",
                ),
                InlineKeyboardButton(
                    text="Отклонить",
                    callback_data=f"{CallbackData.CONTENT_REJECT}:{content_id}:{user_id}",
                ),
            ]
        ]
    )
