from __future__ import annotations

from datetime import datetime, timedelta


def format_until(value: str | None, language: str) -> str:
    if not value:
        return "-" if language == "en" else "—"
    try:
        return datetime.fromisoformat(value).strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return value


def format_timedelta(seconds: int, language: str) -> str:
    if seconds <= 0:
        return "0"
    delta = timedelta(seconds=seconds)
    hours, remainder = divmod(int(delta.total_seconds()), 3600)
    minutes, _seconds = divmod(remainder, 60)
    if language == "en":
        return f"{hours}h {minutes}m"
    return f"{hours}ч {minutes}м"


def start_text() -> str:
    return "🌍 Choose language / Выберите язык:"


def main_menu_text(language: str, first_name: str) -> str:
    if language == "en":
        return (
            f"Hello {first_name}! Here you can watch photos and videos for 💎 "
            "and earn them through referrals.\n\n"
            "🖼 Photo cost: 1💎\n"
            "📹 Video cost: 2💎\n"
            "📂 Category selection: Premium only\n\n"
            "With ⚜️ Premium: 0💎 per view\n"
            "+ access to categories"
        )
    return (
        f"Привет {first_name} ! Здесь ты можешь смотреть фотки и видео за 💎 и "
        "зарабатывать их с помощью реферальной системы.\n\n"
        "🖼 Стоимость фото: 1💎\n"
        "📹 Стоимость видео: 2 💎\n"
        "📂 Выбор категории: Доступен только с premium\n\n"
        "при наличии ⚜️ Premium подписки: 0 💎\n"
        "+ доступ к выбору категории"
    )


def profile_text(
    language: str,
    first_name: str,
    user_id: int,
    balance: int,
    is_premium: bool,
    premium_until: str | None,
    ref_count: int,
    ref_earned: int,
) -> str:
    if is_premium:
        status = (
            f"✅Premium until {format_until(premium_until, language)}"
            if language == "en"
            else f"✅Premium подписка до {format_until(premium_until, language)}"
        )
    else:
        status = "—"
    if language == "en":
        return (
            f"👤 Profile - {first_name}\n\n"
            f"🔑 ID: {user_id}\n\n"
            f"🔰 Status: {status}\n\n"
            f"💸 Balance: {balance} 💎\n\n"
            f"💙 Referrals: {ref_count}\n"
            f"🛍 Earned from refs: {ref_earned} 💎"
        )
    return (
        f"👤 Профиль - {first_name}\n\n"
        f"🔑 ID: {user_id}\n\n"
        f"🔰 Статус: {status}\n\n"
        f"💸 Баланс: {balance} 💎\n\n"
        f"💙 Количество реф-ов: {ref_count}\n"
        f"🛍 Заработано с реф-ов: {ref_earned} 💎"
    )


def topup_text(language: str, balance: int) -> str:
    if language == "en":
        return f"💎 Top up\n\n💸 Balance: {balance} 💎"
    return f"💎 Пополнить\n\n💸 Баланс: {balance} 💎"


def payment_text(language: str, amount: int, rub_price: int) -> str:
    if language == "en":
        return (
            f"🛍 Item: {amount} 💎\n"
            f"👉🏻 Amount due: {rub_price} rub\n\n"
            "💳 Payment method:"
        )
    return (
        f"🛍 Товар: {amount} 💎\n"
        f"👉🏻 Сумма к оплате: {rub_price} руб\n\n"
        "💳 Способ оплаты:"
    )


def premium_text(language: str) -> str:
    if language == "en":
        return (
            "⚜️ Premium subscription\n\n"
            "🖼 Photo , 📹 Video\n\n"
            "- unlimited access (0 💎 per view)\n"
            "- keep content in chat 💬\n"
            "- download and forward content 💾\n"
            "- access to categories"
        )
    return (
        "⚜️ Premium подписка\n\n"
        "🖼 Фото , 📹 Видео\n\n"
        "- неограниченный доступ (0 💎 за просмотр)\n"
        "- сохранение контента в чате бота 💬\n"
        "- возможность скачивать и пересылать контент 💾\n"
        "- доступ к выбору категории"
    )


def referral_text(language: str, ref_link: str) -> str:
    if language == "en":
        return (
            "👥 Referral system\n\n"
            "To become your referral, the user must open the main menu "
            "after selecting a language.\n\n"
            f"Your referral link: {ref_link}\n\n"
            "Earn: 12 💎 for each new referral\n\n"
            "(referral counts only after entering main menu)"
        )
    return (
        "👥 Реферальная система\n\n"
        "Чтобы пользователь стал вашим рефералом, он должен перейти по вашей "
        "реферальной ссылке и зайти в главное меню\n\n"
        f"Ваша реферальная ссылка: {ref_link}\n\n"
        "Получай: 12 💎 за каждого нового реферала\n\n"
        "(реферал засчитывается только после захода в главное меню после выбора языка)"
    )


def daily_bonus_text(language: str, amount: int) -> str:
    if language == "en":
        return f"Daily bonus: +{amount} 💎"
    return f"Ежедневный бонус: +{amount} 💎"


def suggest_text(language: str) -> str:
    if language == "en":
        return (
            "💾 Submissions\n\n"
            "Rewards for uploaded content:\n\n"
            "🖼 Photo: +1 💎\n"
            "📹 Video: +3 💎\n\n"
            "⚠️ minimum video length: 30 seconds\n\n"
            "🔹 You will receive the reward after moderation"
        )
    return (
        "💾 Предложка\n\n"
        "Награды за загруженный контент:\n\n"
        "🖼 Фото: +1 💎\n"
        "📹 Видео: +3 💎\n\n"
        "⚠️ минимальная длительность видео: 30 секунд\n\n"
        "🔹 награду Вы получите после проверки контента"
    )


def suggest_uploaded_text(language: str, count: int) -> str:
    if language == "en":
        return (
            "⏳ Content sent for review "
            f"({count})\n\n"
            "🔹 You can keep sending content or go back to the menu"
        )
    return (
        "⏳ Контент отправлен на проверку "
        f"({count})\n\n"
        "🔹 продолжайте отправку контента или возвращаетесь в меню"
    )


def suggest_rejected_text(language: str) -> str:
    return "❌ Rejected" if language == "en" else "❌ Отклонено"


def suggest_duplicate_text(language: str) -> str:
    if language == "en":
        return (
            "⛔️ Content rejected\n\n"
            "Reason: this content is already in the bot\n\n"
            "🔹 You can keep sending content or go back to the menu"
        )
    return (
        "⛔️ Контент отклонен\n\n"
        "Причина: данный контент уже есть в боте\n\n"
        "🔹 продолжайте отправку контента или возвращаетесь в меню"
    )


def suggest_short_video_text(language: str) -> str:
    if language == "en":
        return (
            "⛔️ Content rejected\n\n"
            "Reason: video duration is less than 30 seconds\n\n"
            "🔹 You can keep sending content or go back to the menu"
        )
    return (
        "⛔️ Контент отклонен\n\n"
        "Причина: длительность видео меньше 30 секунд\n\n"
        "🔹 продолжайте отправку контента или возвращаетесь в меню"
    )


def insufficient_text(language: str) -> str:
    return "💎 Not enough balance" if language == "en" else "💎 У вас недостаточно средств"


def content_unavailable_text(language: str) -> str:
    return (
        "Content is temporarily unavailable" if language == "en" else "Контент временно недоступен"
    )


def category_text(language: str, paid: bool, selected_name: str | None = None) -> str:
    selected_line = ""
    if selected_name:
        selected_line = (
            f"\nSelected: {selected_name}" if language == "en" else f"\nВыбрана: {selected_name}"
        )
    if language == "en":
        base = "Select category:" if not paid else "Category selected!"
    else:
        base = "Выберите категорию:" if not paid else "Категория выбрана!"
    return f"{base}{selected_line}" if selected_line else base


def premium_required_text(language: str) -> str:
    if language == "en":
        return "Category selection is available only with Premium subscription."
    return "Выбор категории доступен только с премиум подпиской."


def admin_text(language: str, total: int, premium: int, content: int) -> str:
    if language == "en":
        return (
            "🛠 Admin panel\n\n"
            f"Users: {total}\n"
            f"Premium: {premium}\n"
            f"Content: {content}"
        )
    return (
        "🛠 Админ-панель\n\n"
        f"Пользователей: {total}\n"
        f"Premium: {premium}\n"
        f"Контента: {content}"
    )


def broadcast_prompt(language: str) -> str:
    return (
        "Send the broadcast text." if language == "en" else "Отправьте текст рассылки."
    )
