from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


class CallbackData:
    LANG = "lang"
    MENU = "menu"
    PROFILE = "profile"
    TOPUP = "topup"
    TOPUP_AMOUNT = "topup_amount"
    TOPUP_PAY = "topup_pay"
    PREMIUM = "premium"
    PREMIUM_BUY = "premium_buy"
    REFERRAL = "referral"
    REF_NOTIFY = "ref_notify"
    BONUS = "bonus"
    PHOTO = "photo"
    VIDEO = "video"
    CATEGORY = "category"
    CATEGORY_SELECT = "category_select"
    CATEGORY_RESET = "category_reset"
    SUGGEST = "suggest"
    ADMIN = "admin"
    ADMIN_BROADCAST = "admin_broadcast"
    CONTENT_APPROVE = "content_approve"
    CONTENT_REJECT = "content_reject"
    LANGUAGE_TOGGLE = "language_toggle"
    BACK = "back"
    BACK_MENU = "back_menu"
    CONTENT_BACK = "content_back"


def language_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data=f"{CallbackData.LANG}:ru"),
        InlineKeyboardButton(text="🇺🇲 English", callback_data=f"{CallbackData.LANG}:en"),
    )
    return builder.as_markup()


def main_menu_keyboard(language: str, is_admin: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if language == "en":
        builder.row(
            InlineKeyboardButton(text="👤 Profile", callback_data=CallbackData.PROFILE),
        )
        builder.row(
            InlineKeyboardButton(text="🖼 Photo", callback_data=CallbackData.PHOTO),
            InlineKeyboardButton(text="📹 Video", callback_data=CallbackData.VIDEO),
        )
        builder.row(
            InlineKeyboardButton(text="📂 Categories", callback_data=CallbackData.CATEGORY),
        )
        builder.row(
            InlineKeyboardButton(text="💾 Submissions", callback_data=CallbackData.SUGGEST),
        )
        if is_admin:
            builder.row(
                InlineKeyboardButton(text="🛠 Admin", callback_data=CallbackData.ADMIN),
            )
        return builder.as_markup()
    builder.row(
        InlineKeyboardButton(text="👤 Профиль", callback_data=CallbackData.PROFILE),
    )
    builder.row(
        InlineKeyboardButton(text="🖼 Фото", callback_data=CallbackData.PHOTO),
        InlineKeyboardButton(text="📹 Видео", callback_data=CallbackData.VIDEO),
    )
    builder.row(
        InlineKeyboardButton(text="📂 Выбор категории", callback_data=CallbackData.CATEGORY),
    )
    builder.row(
        InlineKeyboardButton(text="💾 Предложка", callback_data=CallbackData.SUGGEST),
    )
    if is_admin:
        builder.row(
            InlineKeyboardButton(text="🛠 Админка", callback_data=CallbackData.ADMIN),
        )
    return builder.as_markup()


def back_keyboard(language: str) -> InlineKeyboardMarkup:
    text = "🔙 Back" if language == "en" else "🔙 Назад"
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=CallbackData.BACK)]]
    )


def back_to_menu_keyboard(language: str) -> InlineKeyboardMarkup:
    text = "🔙 Main menu" if language == "en" else "🔙 Главное меню"
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=CallbackData.BACK_MENU)]]
    )


def content_moderation_keyboard(
    submission_id: int, user_id: int, content_type: str
) -> InlineKeyboardMarkup:
    if content_type == "video":
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="✅",
                        callback_data=(
                            f"{CallbackData.CONTENT_APPROVE}:{submission_id}:{user_id}:{content_type}"
                        ),
                    )
                ]
            ]
        )
    reward_text = "1💎"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=reward_text,
                    callback_data=(
                        f"{CallbackData.CONTENT_APPROVE}:{submission_id}:{user_id}:{content_type}"
                    ),
                ),
                InlineKeyboardButton(
                    text="❌",
                    callback_data=f"{CallbackData.CONTENT_REJECT}:{submission_id}:{user_id}",
                ),
            ]
        ]
    )


def profile_keyboard(language: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if language == "en":
        builder.row(
            InlineKeyboardButton(text="💎 Top up", callback_data=CallbackData.TOPUP),
            InlineKeyboardButton(text="⚜️ Premium", callback_data=CallbackData.PREMIUM),
        )
        builder.row(
            InlineKeyboardButton(text="👥 Referral", callback_data=CallbackData.REFERRAL),
        )
        builder.row(
            InlineKeyboardButton(text="🎁 Daily bonus", callback_data=CallbackData.BONUS),
        )
        toggle_text = "🇷🇺 Русский"
    else:
        builder.row(
            InlineKeyboardButton(text="💎 Пополнить", callback_data=CallbackData.TOPUP),
            InlineKeyboardButton(text="⚜️ Premium", callback_data=CallbackData.PREMIUM),
        )
        builder.row(
            InlineKeyboardButton(text="👥 Реферальная система", callback_data=CallbackData.REFERRAL),
        )
        builder.row(
            InlineKeyboardButton(text="🎁 Ежедневный бонус", callback_data=CallbackData.BONUS),
        )
        toggle_text = "🇺🇲 English"
    builder.row(
        InlineKeyboardButton(text=toggle_text, callback_data=CallbackData.LANGUAGE_TOGGLE),
    )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Back" if language == "en" else "🔙 Назад",
            callback_data=CallbackData.BACK,
        ),
    )
    return builder.as_markup()


def topup_keyboard(language: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    amounts = [100, 250, 500, 1000, 2500, 5000, 10000]
    rows = [amounts[:3], amounts[3:6], amounts[6:]]
    for row in rows:
        builder.row(
            *[
                InlineKeyboardButton(
                    text=f"{amount} 💎",
                    callback_data=f"{CallbackData.TOPUP_AMOUNT}:{amount}",
                )
                for amount in row
            ]
        )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Back" if language == "en" else "🔙 Назад",
            callback_data=CallbackData.BACK,
        )
    )
    return builder.as_markup()


def payment_keyboard(language: str, amount: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="⭐ Telegram Stars",
            callback_data=f"{CallbackData.TOPUP_PAY}:{amount}:stars",
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Back" if language == "en" else "🔙 Назад",
            callback_data=CallbackData.TOPUP,
        )
    )
    return builder.as_markup()


def premium_keyboard(language: str, days: list[int]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for day in days:
        builder.row(
            InlineKeyboardButton(
                text=f"{day} дней" if language == "ru" else f"{day} days",
                callback_data=f"{CallbackData.PREMIUM_BUY}:{day}",
            )
        )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Back" if language == "en" else "🔙 Назад",
            callback_data=CallbackData.BACK,
        )
    )
    return builder.as_markup()


def referral_keyboard(language: str, notify_on: bool) -> InlineKeyboardMarkup:
    if language == "en":
        toggle_text = "🔔 Notifications" if notify_on else "🔕 Notifications"
    else:
        toggle_text = "🔔 Оповещения" if notify_on else "🔕 Оповещения"
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=toggle_text, callback_data=CallbackData.REF_NOTIFY),
        InlineKeyboardButton(
            text="🔙 Back" if language == "en" else "🔙 Назад",
            callback_data=CallbackData.BACK,
        ),
    )
    return builder.as_markup()


def insufficient_keyboard(language: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if language == "en":
        builder.row(
            InlineKeyboardButton(text="👥 Referral", callback_data=CallbackData.REFERRAL),
            InlineKeyboardButton(text="💎 Top up", callback_data=CallbackData.TOPUP),
        )
        builder.row(
            InlineKeyboardButton(text="⚜️ Premium", callback_data=CallbackData.PREMIUM),
        )
        builder.row(
            InlineKeyboardButton(text="🔙 Main menu", callback_data=CallbackData.BACK_MENU),
        )
        return builder.as_markup()
    builder.row(
        InlineKeyboardButton(text="👥 Реферальная система", callback_data=CallbackData.REFERRAL),
        InlineKeyboardButton(text="💎 Пополнить", callback_data=CallbackData.TOPUP),
    )
    builder.row(
        InlineKeyboardButton(text="⚜️ Premium", callback_data=CallbackData.PREMIUM),
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Главное меню", callback_data=CallbackData.BACK_MENU),
    )
    return builder.as_markup()


def content_nav_keyboard(language: str, content_type: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if language == "en":
        next_text = "🖼 Photo" if content_type == "photo" else "📹 Video"
        builder.row(
            InlineKeyboardButton(
                text=next_text,
                callback_data=CallbackData.PHOTO if content_type == "photo" else CallbackData.VIDEO,
            ),
            InlineKeyboardButton(text="🔙 Back", callback_data=CallbackData.CONTENT_BACK),
        )
        return builder.as_markup()
    next_text = "🖼 Фото" if content_type == "photo" else "📹 Видео"
    builder.row(
        InlineKeyboardButton(
            text=next_text,
            callback_data=CallbackData.PHOTO if content_type == "photo" else CallbackData.VIDEO,
        ),
        InlineKeyboardButton(text="🔙 Назад", callback_data=CallbackData.CONTENT_BACK),
    )
    return builder.as_markup()


def category_keyboard(
    language: str, categories: dict[int, str], selected_category: int | None
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for category_id, name in categories.items():
        text = f"✅ {name}" if category_id == selected_category else name
        builder.row(
            InlineKeyboardButton(
                text=text,
                callback_data=f"{CallbackData.CATEGORY_SELECT}:{category_id}",
            )
        )
    if selected_category is not None:
        reset_text = "♻️ Reset" if language == "en" else "♻️ Сбросить"
        builder.row(
            InlineKeyboardButton(text=reset_text, callback_data=CallbackData.CATEGORY_RESET),
        )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Back" if language == "en" else "🔙 Назад",
            callback_data=CallbackData.BACK,
        )
    )
    return builder.as_markup()


def admin_keyboard(language: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    text = "📢 Broadcast" if language == "en" else "📢 Рассылка"
    builder.row(
        InlineKeyboardButton(text=text, callback_data=CallbackData.ADMIN_BROADCAST),
    )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Back" if language == "en" else "🔙 Назад",
            callback_data=CallbackData.BACK,
        )
    )
    return builder.as_markup()


def category_locked_keyboard(language: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="⚜️ Premium", callback_data=CallbackData.PREMIUM),
    )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Back" if language == "en" else "🔙 Назад",
            callback_data=CallbackData.BACK,
        )
    )
    return builder.as_markup()
