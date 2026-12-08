"""واجهة تليجرام (نص عادي بدون Markdown لتفادي أخطاء التنسيق مع العربية)."""
import requests

import config

API = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}"


def call(method, **payload):
    try:
        return requests.post(f"{API}/{method}", json=payload, timeout=30).json()
    except Exception as e:
        print(f"[tg] {method} فشل: {e}")
        return {}


def send(text, buttons=None, chat_id=None):
    chat_id = chat_id or config.ADMIN_CHAT_ID
    if not chat_id:
        print("[tg]", text)
        return
    chunks = [text[i:i + 3900] for i in range(0, len(text), 3900)] or [""]
    for i, ch in enumerate(chunks):
        p = {"chat_id": chat_id, "text": ch, "disable_web_page_preview": True}
        if buttons and i == len(chunks) - 1:
            p["reply_markup"] = {"inline_keyboard": buttons}
        call("sendMessage", **p)


def send_photo(url, caption=""):
    call("sendPhoto", chat_id=config.ADMIN_CHAT_ID, photo=url, caption=caption[:1000])


def send_video(url, caption=""):
    call("sendVideo", chat_id=config.ADMIN_CHAT_ID, video=url, caption=caption[:1000])


def remove_buttons(chat_id, message_id):
    call("editMessageReplyMarkup", chat_id=chat_id, message_id=message_id, reply_markup={"inline_keyboard": []})


def answer_cb(cb_id, text=""):
    call("answerCallbackQuery", callback_query_id=cb_id, text=text[:150])


def delete(chat_id, message_id):
    call("deleteMessage", chat_id=chat_id, message_id=message_id)


def set_webhook(url, secret):
    return call("setWebhook", url=url, secret_token=secret, allowed_updates=["message", "callback_query"],
                drop_pending_updates=False)
