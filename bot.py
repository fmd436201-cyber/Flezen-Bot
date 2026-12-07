import os
import re
import time
import asyncio
import requests
from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession

# ================= কনফিগারেশন =================
API_ID = int(os.environ.get("API_ID", 39821662))
API_HASH = os.environ.get("API_HASH", "e6bb0d1ecbe7ba9c4f1d4406150075a0")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9058369898:AAEGEc8rLvuVqPOS4meImytwbYlDNSAnGA8")

STRING_SESSION = os.environ.get(
    "STRING_SESSION",
    "1BVtsOHUBu4MIfwYIzvL7V-piJ_LauVCiVNkGQXfcxgUQ-7EM2efzBxVHqcweGcvTa0gd0eyG0_UeNr9MlO7g4kydpsW_RPYTNwukptUnfjDLCU-1weXAQOjHf7nnMUh2uoonFidA-OReEDGjKKVBcSnMW5Xxj58_5BxHDCXT9f1UDwlItcOb0Rf1Jh_S5je0lziVz4Rha2NArp91AdP0fpDHkb1TozQdhx6F0lhCYX28pQt2vDqxdaQvEuncZuACYVL9c_kMKC_-CY39oybinoG5MUT4S4nq7kkeABhAWFvfSycexL3DHRoib6FW1BKfM3SVTc_QL8gVwKj1x9V-wH-rTjeHdEI="
).strip()

FIREBASE_BASE = "https://flezen-auto-default-rtdb.asia-southeast1.firebasedatabase.app"
VIDEOS_URL = f"{FIREBASE_BASE}/videos.json"
SETTINGS_URL = f"{FIREBASE_BASE}/settings.json"
MINI_APP_BASE = "https://flezen-auto.netlify.app"

POST_CAPTION = """🎬 **Watch Full Viral Video!**

👇 নিচের লিংকে ক্লিক করে ভিডিওটি দেখে নিন:
{share_link}"""

user_client = TelegramClient(StringSession(STRING_SESSION), API_ID, API_HASH)
bot_client = TelegramClient("bot_session", API_ID, API_HASH)

ADMIN_ID = None
WAITING_FOR_CHANNEL = set()


def get_settings():
    try:
        res = requests.get(SETTINGS_URL, timeout=10).json()
        if isinstance(res, dict):
            return {
                "auto_post": res.get("auto_post", False),
                "channel_id": res.get("channel_id", ""),
                "admin_id": res.get("admin_id", 0)
            }
    except Exception:
        pass
    return {"auto_post": False, "channel_id": "", "admin_id": 0}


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
    total_videos = get_video_count()

    text = (
        "⚙️ **Viral Video Hub — Admin Panel**\n\n"
        f"📢 **Public Channel:** `{channel_display}`\n"
        f"🚀 **Channel Auto Post:** {auto_status}\n"
        f"🤖 **Auto Monitor:** ✅ সচল\n"
        f"🎬 **মোট সেভ করা ভিডিও:** `{total_videos} টি`\n\n"
        "💡 *পুরনো বা নতুন যেকোনো ভিডিও যুক্ত করতে সরাসরি এই বটে থাম্বনেইল ছবি পাঠিয়ে ক্যাপশনে Flezen লিংক দিন।*"
    )

    buttons = [
        [Button.inline(toggle_text, b"toggle_autopost")],
        [Button.inline("📢 Public Channel সেট করুন", b"set_channel")],
        [Button.inline("🔄 রিফ্রেশ স্ট্যাটাস", b"refresh_panel")]
    ]
    return text, buttons


async def process_and_save_video(photo_bytes, video_link):
    target_chat = ADMIN_ID or get_settings().get("admin_id")
    if not target_chat:
        return None

    tg_res = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
        data={"chat_id": target_chat, "disable_notification": True},
        files={"photo": ("thumb.jpg", photo_bytes, "image/jpeg")},
        timeout=20
    ).json()

    if not tg_res.get("ok"):
        print("Telegram sendPhoto failed:", tg_res)
        return None

    file_id = tg_res["result"]["photo"][-1]["file_id"]
    temp_msg_id = tg_res["result"]["message_id"]

    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/deleteMessage",
        data={"chat_id": target_chat, "message_id": temp_msg_id},
        timeout=10
    )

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

    await bot_client.send_message(
        target_chat,
        f"✅ **নতুন ভিডিও লাইভ হয়েছে!**\n🔗 **শেয়ার লিংক:** {share_link}"
    )

    settings = get_settings()
    if settings["auto_post"] and settings["channel_id"]:
        try:
            channel_target = settings["channel_id"]
            if str(channel_target).lstrip("-").isdigit():
                channel_target = int(channel_target)

            await bot_client.send_message(
                channel_target,
                POST_CAPTION.format(share_link=share_link),
                link_preview=True
            )
            await bot_client.send_message(target_chat, f"📢 পাবলিক চ্যানেলে (`{settings['channel_id']}`) অটো-পোস্ট সম্পন্ন হয়েছে!")
        except Exception as e:
            await bot_client.send_message(target_chat, f"⚠️ চ্যানেলে অটো-পোস্ট ব্যর্থ হয়েছে: `{e}`\n*(নিশ্চিত করুন বটটি চ্যানেলের Admin করা আছে)*")

    return share_link


# ১. @FlezenUploadBot থেকে অটোমেটিক ভিডিও ধরা
@user_client.on(events.NewMessage(from_users="FlezenUploadBot"))
async def flezen_auto_handler(event):
    if event.photo and event.text:
        match = re.search(r"https?://flezen\.com/s/[A-Za-z0-9_-]+", event.text)
        if match:
            video_link = match.group(0)
            photo_bytes = await event.download_media(bytes)
            await process_and_save_video(photo_bytes, video_link)


# ২. বট অ্যাডমিন প্যানেল (/start বা /admin)
@bot_client.on(events.NewMessage(pattern=r"^/(start|admin)$"))
async def admin_command_handler(event):
    if event.sender_id != ADMIN_ID:
        return
    WAITING_FOR_CHANNEL.discard(event.sender_id)
    text, buttons = build_admin_panel()
    await event.respond(text, buttons=buttons)


# ৩. অ্যাডমিন প্যানেল বাটন হ্যান্ডলার
@bot_client.on(events.CallbackQuery)
async def callback_handler(event):
    if event.sender_id != ADMIN_ID:
        await event.answer("Unauthorized!", alert=True)
        return

    data = event.data.decode("utf-8")

    if data == "toggle_autopost":
        settings = get_settings()
        new_state = not settings["auto_post"]
        if new_state and not settings["channel_id"]:
            await event.answer("⚠️ আগে Public Channel সেট করুন!", alert=True)
            return
        save_settings({"auto_post": new_state})
        text, buttons = build_admin_panel()
        await event.edit(text, buttons=buttons)
        await event.answer(f"Auto Post {'চালু' if new_state else 'বন্ধ'} করা হয়েছে!")

    elif data == "set_channel":
        WAITING_FOR_CHANNEL.add(event.sender_id)
        await event.respond(
            "📢 আপনার পাবলিক চ্যানেলের **Username** (যেমন: `@yourchannel`) অথবা **Channel ID** (যেমন: `-1001234567890`) লিখে পাঠান:\n\n"
            "*(বিঃদ্রঃ বটটিকে অবশ্যই ওই চ্যানেলের Admin বানাতে হবে)*"
        )
        await event.answer()

    elif data == "refresh_panel":
        text, buttons = build_admin_panel()
        await event.edit(text, buttons=buttons)
        await event.answer("আপডেট হয়েছে!")


# ৪. চ্যানেল আইডি সেভ এবং ম্যানুয়াল ছবি+লিংক আপলোড হ্যান্ডলার
@bot_client.on(events.NewMessage)
async def bot_message_handler(event):
    if event.sender_id != ADMIN_ID or (event.text and event.text.startswith("/")):
        return

    if event.sender_id in WAITING_FOR_CHANNEL and event.text:
        channel_val = event.text.strip()
        save_settings({"channel_id": channel_val})
        WAITING_FOR_CHANNEL.discard(event.sender_id)
        await event.respond(f"✅ পাবলিক চ্যানেল সেট হয়েছে: `{channel_val}`")
        text, buttons = build_admin_panel()
        await event.respond(text, buttons=buttons)
        return

    if event.photo and event.text:
        match = re.search(r"https?://flezen\.com/s/[A-Za-z0-9_-]+", event.text)
        if match:
            wait_msg = await event.respond("⏳ ভিডিওটি প্রসেস ও আপলোড হচ্ছে...")
            video_link = match.group(0)
            photo_bytes = await event.download_media(bytes)
            await process_and_save_video(photo_bytes, video_link)
            await wait_msg.delete()


async def main():
    global ADMIN_ID
    await user_client.start()
    me = await user_client.get_me()
    ADMIN_ID = me.id
    save_settings({"admin_id": ADMIN_ID})
    print(f"✅ User Client Active | Admin ID: {ADMIN_ID}")

    await bot_client.start(bot_token=BOT_TOKEN)
    print("✅ Bot Admin Panel Active!")

    await asyncio.gather(
        user_client.run_until_disconnected(),
        bot_client.run_until_disconnected()
    )


if __name__ == "__main__":
    asyncio.run(main())
