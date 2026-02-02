from aiogram import Bot

from bot.runtime import runtime


async def replace_message(bot: Bot, user_id: int, text: str, reply_markup=None) -> int:
    if runtime is None:
        raise RuntimeError("Runtime is not initialized")
    last_message_id = runtime.state.get_last(user_id)
    if last_message_id:
        try:
            await bot.edit_message_text(
                chat_id=user_id,
                message_id=last_message_id,
                text=text,
                reply_markup=reply_markup,
            )
            return last_message_id
        except Exception:
            pass
    message = await bot.send_message(chat_id=user_id, text=text, reply_markup=reply_markup)
    runtime.state.set_last(user_id, message.message_id)
    return message.message_id


async def delete_incoming(bot: Bot, chat_id: int, message_id: int) -> None:
    try:
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        return
