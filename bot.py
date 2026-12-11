import re
import time
import random
import asyncio
import requests
from datetime import datetime, timezone, timedelta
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

# বাংলাদেশ টাইমজোন (UTC+6)
BD_TZ = timezone(timedelta(hours=6))

POST_CAPTION = """🎬 **Watch Full Viral Video!**

👇 নিচের লিংকে ক্লিক করে ভিডিওটি দেখে নিন:
{share_link}"""

user_client = TelegramClient(StringSession(STRING_SESSION), API_ID, API_HASH)
ADMIN_STATE = None  # "ADD_CHANNEL", "REMOVE_CHANNEL", "WAITING_AD_LINK", "WAITING_SCHEDULE"


def get_settings():
    try:
        res = requests.get(SETTINGS_URL, timeout=10).json()
        if isinstance(res, dict):
            schedules = res.get("schedules", [])
            if not isinstance(schedules, list):
                schedules = []

            channels = res.get("channels", [])
            if not isinstance(channels, list):
                channels = []

            # আগের সিঙ্গেল channel_id থাকলে সেটিকেও লিস্টে মাইগ্রেট করা
            legacy_ch = res.get("channel_id", "")
            if legacy_ch and legacy_ch not in channels:
                channels.append(legacy_ch)

            return {
                "auto_post": res.get("auto_post", False),
                "schedule_enabled": res.get("schedule_enabled", False),
                "channels": channels,
                "ad_link": res.get("ad_link", ""),
                "schedules": schedules
            }
    except Exception:
        pass
    return {
        "auto_post": False,
        "schedule_enabled": False,
        "channels": [],
        "ad_link": "",
        "schedules": []
    }


def save_settings(data):
    try:
        requests.patch(SETTINGS_URL, json=data, timeout=10)
    except Exception as e:
        print(f"Settings save error: {e}")


def get_all_videos():
    try:
        res = requests.get(VIDEOS_URL, timeout=10).json()
        if isinstance(res, dict):
            return [v for v in res.values() if isinstance(v, dict) and v.get("id") and v.get("link")]
    except Exception:
        pass
    return []


def format_time_12h(time_24):
    try:
        dt = datetime.strptime(time_24, "%H:%M")
        return dt.strftime("%I:%M %p")
    except Exception:
        return time_24


def parse_user_time(time_str):
    t = time_str.strip().upper()
    for fmt in ("%I:%M %p", "%I:%M%p", "%H:%M"):
        try:
            dt = datetime.strptime(t, fmt)
            return dt.strftime("%H:%M")
        except ValueError:
            continue
    return None


def build_admin_panel():
    settings = get_settings()
    auto_status = "✅ চালু (ON)" if settings["auto_post"] else "❌ বন্ধ (OFF)"
    toggle_text = "🔴 Instant Auto Post বন্ধ করুন" if settings["auto_post"] else "🟢 Instant Auto Post চালু করুন"

    sched_status = "✅ চালু (ON)" if settings["schedule_enabled"] else "❌ বন্ধ (OFF)"
    sched_toggle_text = "⏸ Schedule Post বন্ধ করুন" if settings["schedule_enabled"] else "▶️ Schedule Post চালু করুন"

    channels = settings["channels"]
    if channels:
        ch_lines = "\n".join([f"   {i+1}. `{ch}`" for i, ch in enumerate(channels)])
    else:
        ch_lines = "   • কোনো চ্যানেল সেট করা নেই"

    ad_display = settings["ad_link"] if settings["ad_link"] else "সেট করা নেই"
    videos = get_all_videos()

    schedules = settings["schedules"]
    if schedules:
        sched_lines = "\n".join(
            [f"   • `{format_time_12h(s['time'])}` ➔ **{s['count']} টি** র‍্যান্ডম পোস্ট" for s in schedules]
        )
    else:
        sched_lines = "   • কোনো শিডিউল সেট করা নেই"

    text = (
        "⚙️ **Viral Video Hub — Admin Panel**\n\n"
        f"📢 **Public Channels ({len(channels)} টি):**\n{ch_lines}\n\n"
        f"🚀 **Instant Auto Post (নতুন ভিডিও):** {auto_status}\n"
        f"⏰ **Scheduled Random Post (পুরনো ভিডিও):** {sched_status}\n"
        f"💰 **Ads Link:** `{ad_display}`\n"
        f"🎬 **মোট সেভ করা ভিডিও:** `{len(videos)} টি`\n\n"
        f"🕒 **সেট করা শিডিউল (BD Time):**\n{sched_lines}"
    )

    reply_markup = {
        "inline_keyboard": [
            [{"text": toggle_text, "callback_data": "toggle_autopost"}],
            [{"text": sched_toggle_text, "callback_data": "toggle_schedule"}],
            [
                {"text": "➕ Channel যোগ করুন", "callback_data": "add_channel"},
                {"text": "➖ Channel রিমুভ", "callback_data": "remove_channel"}
            ],
            [{"text": "⏰ শিডিউল টাইম ও পোস্ট সংখ্যা যোগ", "callback_data": "add_schedule"}],
            [
                {"text": "🗑 শিডিউল মুছুন", "callback_data": "clear_schedules"},
                {"text": "💰 Ads Link সেট", "callback_data": "set_ad_link"}
            ],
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


def post_video_to_all_channels(channels, video_id):
    share_link = f"{MINI_APP_BASE}/?v={video_id}"
    caption = POST_CAPTION.format(share_link=share_link)
    success_list = []
    failed_list = []

    for ch in channels:
        res = send_bot_msg(ch, caption, disable_preview=False)
        if res.get("ok"):
            success_list.append(ch)
        else:
            err = res.get("description", "Error")
            failed_list.append(f"{ch} ({err})")
        time.sleep(0.5)

    return success_list, failed_list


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
    if settings["auto_post"] and settings["channels"]:
        ok_chs, fail_chs = post_video_to_all_channels(settings["channels"], video_id)
        if ok_chs:
            send_bot_msg(ADMIN_ID, f"📢 **{len(ok_chs)} টি** চ্যানেলে অটো-পোস্ট সম্পন্ন: `{', '.join(ok_chs)}`")
        if fail_chs:
            send_bot_msg(ADMIN_ID, f"⚠️ কিছু চ্যানেলে পোস্ট ব্যর্থ হয়েছে:\n`{', '.join(fail_chs)}`")

    return share_link


async def process_photo_bytes(photo_bytes, video_link):
    tg_res = requests.post(
        f"{BOT_API}/sendPhoto",
        data={"chat_id": ADMIN_ID, "disable_notification": True},
        files={"photo": ("thumb.jpg", photo_bytes, "image/jpeg")},
        timeout=20
    ).json()

    if not tg_res.get("ok"):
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


# ২. শিডিউল অটো-পোস্ট ব্যাকগ্রাউন্ড লুপ (সব চ্যানেলে র‍্যান্ডম পোস্ট)
async def scheduled_poster_loop():
    executed_slots = set()
    print("⏰ Scheduled Random Poster Active (Multi-Channel, BD Time)!")

    while True:
        try:
            now_bd = datetime.now(BD_TZ)
            current_hm = now_bd.strftime("%H:%M")
            slot_key = now_bd.strftime("%Y-%m-%d_%H:%M")

            if len(executed_slots) > 50:
                today_prefix = now_bd.strftime("%Y-%m-%d")
                executed_slots = {k for k in executed_slots if k.startswith(today_prefix)}

            if slot_key not in executed_slots:
                settings = await asyncio.to_thread(get_settings)
                if settings["schedule_enabled"] and settings["channels"] and settings["schedules"]:
                    matched = [s for s in settings["schedules"] if s.get("time") == current_hm]
                    if matched:
                        executed_slots.add(slot_key)
                        total_to_post = sum(int(s.get("count", 1)) for s in matched)
                        videos = await asyncio.to_thread(get_all_videos)

                        if videos:
                            sample_size = min(total_to_post, len(videos))
                            chosen_videos = random.sample(videos, sample_size)
                            posted_ok = 0

                            for vid in chosen_videos:
                                ok_chs, _ = await asyncio.to_thread(
                                    post_video_to_all_channels,
                                    settings["channels"],
                                    vid["id"]
                                )
                                if ok_chs:
                                    posted_ok += 1
                                await asyncio.sleep(2)

                            await asyncio.to_thread(
                                send_bot_msg,
                                ADMIN_ID,
                                f"⏰ **শিডিউল পোস্ট সম্পন্ন ({format_time_12h(current_hm)})!**\n"
                                f"📢 টার্গেট চ্যানেল: `{len(settings['channels'])} টি`\n"
                                f"🎬 পুরনো ভিডিও থেকে **{posted_ok} টি** র‍্যান্ডম পোস্ট সব চ্যানেলে পাঠানো হয়েছে।"
                            )
                        else:
                            await asyncio.to_thread(
                                send_bot_msg,
                                ADMIN_ID,
                                "⚠️ শিডিউল সময় হয়েছিল, কিন্তু ডাটাবেসে কোনো পুরনো ভিডিও পাওয়া যায়নি।"
                            )
        except Exception as e:
            print("Scheduler loop error:", e)

        await asyncio.sleep(15)


# ৩. বট অ্যাডমিন প্যানেল ও ম্যানুয়াল আপলোড পোলিং লুপ
async def bot_polling_loop():
    global ADMIN_STATE
    offset = 0
    print("✅ Bot Admin Panel Active (Multi-Channel HTTP API)!")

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
                        if new_state and not settings["channels"]:
                            requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "⚠️ আগে অন্তত ১টি Public Channel যোগ করুন!", "show_alert": True})
                            continue
                        save_settings({"auto_post": new_state})
                        text, markup = build_admin_panel()
                        requests.post(f"{BOT_API}/editMessageText", json={"chat_id": chat_id, "message_id": msg_id, "text": text, "parse_mode": "Markdown", "reply_markup": markup})
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": f"Instant Auto Post {'চালু' if new_state else 'বন্ধ'} হয়েছে!"})

                    elif action == "toggle_schedule":
                        settings = get_settings()
                        new_state = not settings["schedule_enabled"]
                        if new_state and not settings["channels"]:
                            requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "⚠️ আগে অন্তত ১টি Public Channel যোগ করুন!", "show_alert": True})
                            continue
                        if new_state and not settings["schedules"]:
                            requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "⚠️ আগে অন্তত ১টি শিডিউল টাইম যোগ করুন!", "show_alert": True})
                            continue
                        save_settings({"schedule_enabled": new_state})
                        text, markup = build_admin_panel()
                        requests.post(f"{BOT_API}/editMessageText", json={"chat_id": chat_id, "message_id": msg_id, "text": text, "parse_mode": "Markdown", "reply_markup": markup})
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": f"Schedule Post {'চালু' if new_state else 'বন্ধ'} হয়েছে!"})

                    elif action == "add_channel":
                        ADMIN_STATE = "ADD_CHANNEL"
                        send_bot_msg(
                            chat_id,
                            "📢 আপনার পাবলিক চ্যানেলের **Username** (যেমন: `@channel1`) অথবা **Channel ID** (যেমন: `-1001234567890`) লিখে পাঠান:\n\n"
                            "💡 *একসাথে একাধিক চ্যানেল যোগ করতে কমা দিয়ে লিখুন:*\n"
                            "`@channel1, @channel2, -1001234567890`\n\n"
                            "*(বিঃদ্রঃ বটটিকে অবশ্যই সবগুলো চ্যানেলের Admin বানাতে হবে)*"
                        )
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id})

                    elif action == "remove_channel":
                        settings = get_settings()
                        if not settings["channels"]:
                            requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "কোনো চ্যানেল যোগ করা নেই!", "show_alert": True})
                            continue
                        ADMIN_STATE = "REMOVE_CHANNEL"
                        ch_list = "\n".join([f"• `{c}`" for c in settings["channels"]])
                        send_bot_msg(
                            chat_id,
                            f"🗑 যেই চ্যানেলটি রিমুভ করতে চান সেটি নিচের তালিকা থেকে কপি করে পাঠান:\n\n{ch_list}\n\n"
                            "*(সব চ্যানেল একসাথে মুছতে `all` লিখে পাঠান)*"
                        )
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id})

                    elif action == "add_schedule":
                        ADMIN_STATE = "WAITING_SCHEDULE"
                        send_bot_msg(
                            chat_id,
                            "⏰ **বাংলাদেশ সময় (BD Time)** অনুযায়ী শিডিউল টাইম ও পোস্ট সংখ্যা লিখে পাঠান:\n\n"
                            "📌 **ফরম্যাট:** `সময় = পোস্ট সংখ্যা`\n"
                            "✅ **উদাহরণ:** `10:00 AM = 2, 03:00 PM = 1, 09:30 PM = 3`"
                        )
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id})

                    elif action == "clear_schedules":
                        save_settings({"schedules": [], "schedule_enabled": False})
                        text, markup = build_admin_panel()
                        requests.post(f"{BOT_API}/editMessageText", json={"chat_id": chat_id, "message_id": msg_id, "text": text, "parse_mode": "Markdown", "reply_markup": markup})
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "🗑 সব শিডিউল মুছে ফেলা হয়েছে!"})

                    elif action == "set_ad_link":
                        ADMIN_STATE = "WAITING_AD_LINK"
                        send_bot_msg(chat_id, "💰 আপনার **Adsterra / Monetag Direct Link** টি পেস্ট করে পাঠান (যেমন: `https://...`):\n\n*(অ্যাড লিংক বন্ধ করতে চাইলে `off` লিখে পাঠান)*")
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id})

                    elif action == "refresh_panel":
                        text, markup = build_admin_panel()
                        requests.post(f"{BOT_API}/editMessageText", json={"chat_id": chat_id, "message_id": msg_id, "text": text, "parse_mode": "Markdown", "reply_markup": markup})
                        requests.post(f"{BOT_API}/answerCallbackQuery", json={"callback_query_id": cq_id, "text": "আপডেট হয়েছে!"})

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

                    elif ADMIN_STATE == "ADD_CHANNEL" and text and not text.startswith("/"):
                        settings = get_settings()
                        channels = settings["channels"]
                        new_items = [c.strip() for c in text.replace("\n", ",").split(",") if c.strip()]
                        added = []
                        for item in new_items:
                            if item not in channels:
                                channels.append(item)
                                added.append(item)
                        save_settings({"channels": channels, "channel_id": ""})
                        ADMIN_STATE = None
                        send_bot_msg(chat_id, f"✅ **{len(added)} টি** নতুন চ্যানেল যুক্ত হয়েছে: `{', '.join(added) if added else 'ইতিমধ্যে যুক্ত আছে'}`")
                        panel_text, markup = build_admin_panel()
                        send_bot_msg(chat_id, panel_text, reply_markup=markup)

                    elif ADMIN_STATE == "REMOVE_CHANNEL" and text and not text.startswith("/"):
                        val = text.strip()
                        settings = get_settings()
                        channels = settings["channels"]
                        if val.lower() == "all":
                            save_settings({"channels": [], "channel_id": "", "auto_post": False, "schedule_enabled": False})
                            ADMIN_STATE = None
                            send_bot_msg(chat_id, "🗑 সবগুলো চ্যানেল রিমুভ করা হয়েছে।")
                        elif val in channels:
                            channels.remove(val)
                            save_settings({"channels": channels, "channel_id": ""})
                            ADMIN_STATE = None
                            send_bot_msg(chat_id, f"✅ চ্যানেল রিমুভ হয়েছে: `{val}`")
                        else:
                            send_bot_msg(chat_id, "⚠️ তালিকা থেকে সঠিক চ্যানেলের নাম বা আইডি কপি করে পাঠান।")
                            continue
                        panel_text, markup = build_admin_panel()
                        send_bot_msg(chat_id, panel_text, reply_markup=markup)

                    elif ADMIN_STATE == "WAITING_SCHEDULE" and text and not text.startswith("/"):
                        settings = get_settings()
                        existing = {s["time"]: s["count"] for s in settings["schedules"]}
                        entries = [item.strip() for item in text.replace("\n", ",").split(",") if item.strip()]
                        added_count = 0

                        for entry in entries:
                            if "=" in entry:
                                t_part, c_part = entry.split("=", 1)
                                parsed_t = parse_user_time(t_part)
                                try:
                                    cnt = max(1, min(20, int(c_part.strip())))
                                except ValueError:
                                    cnt = 1
                                if parsed_t:
                                    existing[parsed_t] = cnt
                                    added_count += 1

                        if added_count > 0:
                            new_schedules = [{"time": k, "count": existing[k]} for k in sorted(existing.keys())]
                            save_settings({"schedules": new_schedules, "schedule_enabled": True})
                            ADMIN_STATE = None
                            send_bot_msg(chat_id, f"✅ **{added_count} টি** শিডিউল সেট ও চালু করা হয়েছে!")
                            panel_text, markup = build_admin_panel()
                            send_bot_msg(chat_id, panel_text, reply_markup=markup)
                        else:
                            send_bot_msg(chat_id, "⚠️ সঠিক ফরম্যাটে লিখুন। উদাহরণ: `10:00 AM = 2, 08:30 PM = 3`")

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
        bot_polling_loop(),
        scheduled_poster_loop()
    )


if __name__ == "__main__":
    asyncio.run(main())
