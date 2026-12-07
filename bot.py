import re
import time
import asyncio
import requests
from telethon import TelegramClient, events
from telethon.sessions import StringSession

# ================= কনফিগারেশন =================
API_ID = 39821662
API_HASH = "e6bb0d1ecbe7ba9c4f1d4406150075a0"
BOT_TOKEN = "9058369898:AAEGEc8rLvuVqPOS4meImytwbYlDNSAnGA8"
ADMIN_ID = 8656705096

STRING_SESSION = "1BVtsOHUBu4MIfwYIzvL7V-piJ_LauVCiVNkGQXfcxgUQ-7EM2efzBxVHqcweGcvTa0gd0eyG0_UeNr9MlO7g4kydpsW_RPYTNwukptUnfjDLCU-1weXAQOjHf7nnMUh2uoonFidA-OReEDGjKKVBcSnMW5Xxj58_5BxHDCXT9f1UDwlItcOb0Rf1Jh_S5je0lziVz4Rha2NArp91AdP0fpDHkb1TozQdhx6F0lhCYX28pQt2vDqxdaQvEuncZuACYVL9c_kMKC_-CY39oybinoG5MUT4S4nq7kkeABhAWFvfSycexL3DHRoib6FW1BKfM3SVTc_QL8gVwKj1x9V-wH-rTjeHdEI="

FIREBASE_BASE = "https://flezen-auto-default-rtdb.asia-southeast1.firebasedatabase.app"
VIDEOS_URL = f"{FIREBASE_BASE}/videos.json"
SETTINGS_URL = f"{FIREBASE_BASE}/settings.json"
MINI_APP_BASE = "https://flezen-auto.netlify.app"
BOT_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

POST_CAPTION = """🎬 **Watch Full Viral Video!**

👇 নিচের লিংকে ক্লিক করে ভিডিওটি দেখে নিন:
{share_link}"""

user_client = TelegramClient(StringSession(STRING_SESSION), API_ID, API_HASH)
ADMIN_STATE = None  # "WAITING_CHANNEL" অথবা "WAITING_AD_LINK"


def get_settings():
    try:
        res = requests.get(SETTINGS_URL, timeout=10).json()
        if isinstance(res, dict):
            return {
                "auto_post": res.get("auto_post", False),
                "channel_id": res.get("channel_id", ""),
                "ad_link": res.get("ad_link", "")
            }
    except Exception:
        pass
    return {"auto_post": False, "channel_id": "", "ad_link": ""}


def save_settings(data):
    try:
        requests.patch(SETTINGS_URL, json=data, timeout=10)
    except Exception as e:
        print(f"Settings save error: {e}")


def get_video_count():
    try:
        res = requests.get(VIDEOS_URL, timeout=10).json()
        if isinstance(res, dict):
            return len(res)
    except Exception:
        pass
    return 0


def build_admin_panel():
    settings = get_settings()
    auto_status = "✅ চালু (ON)" if settings["auto_post"] else "❌ বন্ধ (OFF)"
    toggle_text = "🔴 Auto Post বন্ধ করুন" if settings["auto_post"] else "🟢 Auto Post চালু করুন"
    channel_display = settings["channel_id"] if settings["channel_id"] else "সেট করা নেই"
    ad_display = settings["ad_link"] if settings["ad_link"] else "সেট করা নেই"
    total_videos = get_video_count()

    text = (
        "⚙️ **Viral Video Hub — Admin Panel**\n\n"
        f"📢 **Public Channel:** `{channel_display}`\n"
        f"🚀 **Channel Auto Post:** {auto_status}\n"
        f"💰 **Ads Link:** `{ad_display}`\n"
        f"🤖 **Auto Monitor:** ✅ সচল\n"
        f"🎬 **মোট সেভ করা ভিডিও:** `{total_videos} টি`\n\n"
        "💡 *পুরনো বা নতুন ভিডিও যোগ করতে সরাসরি এই বটে থাম্বনেইল ছবি পাঠিয়ে ক্যাপশনে Flezen লিংক দিন।*"
    )

    reply_markup = {
        "inline_keyboard": [
            [{"text": toggle_text, "callback_data": "toggle_autopost"}],
            [{"text": "📢 Public Channel সেট করুন", "callback_data": "set_channel"}],
            [{"text": "💰 Ads Link সেট / পরিবর্তন করুন", "callback_data": "set_ad_link"}],
            [{"text": "🔄 রিফ্রেশ স্ট্যাটাস", "callback_data": "refresh_panel"}]
        ]
    }
    return text, reply_markup


def send_bot_msg(chat_id, text, reply_markup=None, disable_preview=True):
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": disable_preview
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        return requests.post(f"{BOT_API}/sendMessage", json=payload, timeout=15).json()
    except Exception as e:
        print("send_bot_msg error:", e)
        return {}


def save_video_with_file_id(file_id, video_link):
    video_id = str(int(time.time() * 1000))[-10:]
    thumb_url = f"{MINI_APP_BASE}/thumb/{file_id}.jpg"
    share_link = f"{MINI_APP_BASE}/?v={video_id}"

    payload = {
        "id": video_id,
        "link": video_link,
        "thumbnail": thumb_url,
        "created_at": int(time.time())
    }
    requests.post(VIDEOS_URL, json=payload, timeout=10)

    send_bot_msg(
        ADMIN_ID,
        f"✅ **নতুন ভিডিও লাইভ হয়েছে!**\n🔗 **শেয়ার লিংক:** {share_link}",
        disable_preview=True
    )

    settings = get_settings()
    if settings["auto_post"] and settings["channel_id"]:
        res = send_bot_msg(
            settings["channel_id"],
            POST_CAPTION.format(share_link=share_link),
            disable_preview=False
        )
        if res.get("ok"):
            send_bot_msg(ADMIN_ID, f"📢 পাবলিক চ্যানেলে (`{settings['channel_id']}`) অটো-পোস্ট সম্পন্ন হয়েছে!")
        else:
            err = res.get("description", "Unknown error")
            send_bot_msg(ADMIN_ID, f"⚠️ চ্যানেলে অটো-পোস্ট ব্যর্থ হয়েছে: `{err}`\n*(নিশ্চিত করুন বটটি চ্যানেলের Admin করা আছে)*")

    return share_link


async def process_photo_bytes(photo_bytes, video_link):
    tg_res = requests.post(
        f"{BOT_API}/sendPhoto",
        data={"chat_id": ADMIN_ID, "disable_notification": True},
        files={"photo": ("thumb.jpg", photo_bytes, "image/jpeg")},
        timeout=20
    ).json()

    if not tg_res.get("ok"):
        print("Telegram sendPhoto failed:", tg_res)
        return

    file_id = tg_res["result"]["photo"][-1]["file_id"]
    temp_msg_id = tg_res["result"]["message_id"]

    requests.post(
        f"{BOT_API}/deleteMessage",
        json={"chat_id": ADMIN_ID, "message_id": temp_msg_id},
        timeout=10
    )
    save_video_with_file_id(file_id, video_link)


# ১. @FlezenUploadBot থেকে অটোমেটিক ভিডিও ধরা
@user_client.on(events.NewMessage(from_users="FlezenUploadBot"))
async def flezen_auto_handler(event):
    if event.photo and event.text:
        match = re.search(r"https?://flezen\.com/s/[A-Za-z0-9_-]+", event.text)
        if match:
            video_link = match.group(0)
            photo_bytes = await event.download_media(bytes)
            await process_photo_bytes(photo_bytes, video_link)


# ২. বট অ্যাডমিন প্যানেল ও ম্যানুয়াল আপলোড পোলিং লুপ
async def bot_polling_loop():
    global ADMIN_STATE
    offset = 0
    print("✅ Bot Admin Panel Active (HTTP API)!")

    while True:
        try:
            resp = await asyncio.to_thread(
                requests.get,
                f"{BOT_API}/getUpdates",
                params={"offset": offset, "timeout": 25},
                timeout=35
            )
            data = resp.json()
            if not data.get("ok"):
                await asyncio.sleep(2)
                continue

            for update in data.get("result", []):
                offset = update["update_id"] + 1

                # বাটন ক্লিক (Callback Query)
                if "callback_query" in update:
                    cq = update["callback_query"]
                    user_id = cq["from"]["id"]
                    cq_id = cq["id"]
                    msg_id = cq["message"]["message_id"]
                    chat_id = cq["message"]["chat"]["id"]
                    action = cq.get("data", "")

                    if user_id != ADMIN_ID:
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "Unauthorized!", "show_alert": True})
                        continue

                    if action == "toggle_autopost":
                        settings = get_settings()
                        new_state = not settings["auto_post"]
                        if new_state and not settings["channel_id"]:
                            requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "⚠️ আগে Public Channel সেট করুন!", "show_alert": True})
                            continue
                        save_settings({"auto_post": new_state})
                        text, markup = build_admin_panel()
                        requests.post(f"{BOT_API}/editMessageText", json={"chat_id": chat_id, "message_id": msg_id, "text": text, "parse_mode": "Markdown", "reply_markup": markup})
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": f"Auto Post {'চালু' if new_state else 'বন্ধ'} করা হয়েছে!"})

                    elif action == "set_channel":
                        ADMIN_STATE = "WAITING_CHANNEL"
                        send_bot_msg(chat_id, "📢 আপনার পাবলিক চ্যানেলের **Username** (যেমন: `@yourchannel`) অথবা **Channel ID** (যেমন: `-1001234567890`) লিখে পাঠান:\n\n*(বিঃদ্রঃ বটটিকে অবশ্যই ওই চ্যানেলের Admin বানাতে হবে)*")
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id})

                    elif action == "set_ad_link":
                        ADMIN_STATE = "WAITING_AD_LINK"
                        send_bot_msg(
                            chat_id,
                            "💰 আপনার **Adsterra / Monetag Direct Link** টি পেস্ট করে পাঠান (যেমন: `https://...`):\n\n"
                            "*(অ্যাড লিংক বন্ধ/রিমুভ করতে চাইলে `off` লিখে পাঠান)*"
                        )
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id})

                    elif action == "refresh_panel":
                        text, markup = build_admin_panel()
                        requests.post(f"{BOT_API}/editMessageText", json={"chat_id": chat_id, "message_id": msg_id, "text": text, "parse_mode": "Markdown", "reply_markup": markup})
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "আপডেট হয়েছে!"})

                # মেসেজ হ্যান্ডলার
                elif "message" in update:
                    msg = update["message"]
                    user_id = msg.get("from", {}).get("id")
                    chat_id = msg.get("chat", {}).get("id")
                    text = msg.get("text", "")
                    caption = msg.get("caption", "")

                    if user_id != ADMIN_ID:
                        continue

                    if text in ("/start", "/admin"):
                        ADMIN_STATE = None
                        panel_text, markup = build_admin_panel()
                        send_bot_msg(chat_id, panel_text, reply_markup=markup)

                    elif ADMIN_STATE == "WAITING_CHANNEL" and text and not text.startswith("/"):
                        channel_val = text.strip()
                        save_settings({"channel_id": channel_val})
                        ADMIN_STATE = None
                        send_bot_msg(chat_id, f"✅ পাবলিক চ্যানেল সেট হয়েছে: `{channel_val}`")
                        panel_text, markup = build_admin_panel()
                        send_bot_msg(chat_id, panel_text, reply_markup=markup)

                    elif ADMIN_STATE == "WAITING_AD_LINK" and text and not text.startswith("/"):
                        val = text.strip()
                        if val.lower() == "off":
                            save_settings({"ad_link": ""})
                            ADMIN_STATE = None
                            send_bot_msg(chat_id, "🔴 Ads Link রিমুভ করা হয়েছে।")
                        elif val.startswith("http://") or val.startswith("https://"):
                            save_settings({"ad_link": val})
                            ADMIN_STATE = None
                            send_bot_msg(chat_id, f"✅ নতুন Ads Link সেট হয়েছে:\n`{val}`")
                        else:
                            send_bot_msg(chat_id, "⚠️ সঠিক লিংক দিন (`http://` বা `https://` দিয়ে শুরু হতে হবে) অথবা বন্ধ করতে `off` লিখুন।")
                            continue

                        panel_text, markup = build_admin_panel()
                        send_bot_msg(chat_id, panel_text, reply_markup=markup)

                    elif "photo" in msg and caption:
                        match = re.search(r"https?://flezen\.com/s/[A-Za-z0-9_-]+", caption)
                        if match:
                            file_id = msg["photo"][-1]["file_id"]
                            save_video_with_file_id(file_id, match.group(0))

        except Exception as e:
            print("Polling error:", e)
            await asyncio.sleep(3)


async def main():
    await user_client.start()
    print(f"✅ User Client Active | Admin ID: {ADMIN_ID}")
    await asyncio.gather(
        user_client.run_until_disconnected(),
        bot_polling_loop()
    )


if __name__ == "__main__":
    asyncio.run(main())
