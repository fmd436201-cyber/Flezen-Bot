import os
import re
import time
import requests
from telethon import TelegramClient, events
from telethon.sessions import StringSession

API_ID = 39935562
API_HASH = '0dce340be473504b335286e7cb8ce93f'
STRING_SESSION = '1BVtsOHUBu4MIfwYIzvL7V-piJ_LauVCiVNkGQXfcxgUQ-7EM2efzBxVHqcweGcvTa0gd0eyG0_UeNr9MlO7g4kydpsW_RPYTNwukptUnfjDLCU-1weXAQOjHf7nnMUh2uoonFidA-OReEDGjKKVBcSnMW5Xxj58_5BxHDCXT9f1UDwlItcOb0Rf1Jh_S5je0lziVz4Rha2NArp91AdP0fpDHkb1TozQdhx6F0lhCYX28pQt2vDqxdaQvEuncZuACYVL9c_kMKC_-CY39oybinoG5MUT4S4nq7kkeABhAWFvfSycexL3DHRoib6FW1BKfM3SVTc_QL8gVwKj1x9V-wH-rTjeHdEI='

FLEZEN_BOT = 'FlezenUploadBot'
NETLIFY_SITE_URL = 'https://flezen-auto.netlify.app'
BOT_TOKEN = '9058369898:AAEGEc8rLvuVqPOS4meImytwbYlDNSAnGA8'
WORKER_URL = 'https://tg-direct-img.fmd436201.workers.dev'
FIREBASE_DB_URL = 'https://flezen-auto-default-rtdb.asia-southeast1.firebasedatabase.app/videos.json'

client = TelegramClient(StringSession(STRING_SESSION), API_ID, API_HASH)

@client.on(events.NewMessage(from_users=FLEZEN_BOT))
async def handler(event):
    text = event.raw_text or ""
    urls = re.findall(r'https?://[^\s]+', text)
    
    if urls and event.photo:
        video_link = urls[0]
        timestamp = int(time.time())
        local_img = f'temp_{timestamp}.jpg'
        await event.download_media(file=local_img)

        try:
            me = await client.get_me()
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
            with open(local_img, 'rb') as img:
                res = requests.post(
                    url, 
                    data={'chat_id': me.id, 'disable_notification': True}, 
                    files={'photo': img}
                ).json()
            
            if res.get('ok'):
                file_id = res['result']['photo'][-1]['file_id']
                thumb_url = f"{WORKER_URL}/{file_id}"

                video_data = {
                    'id': str(timestamp),
                    'thumbnail': thumb_url,
                    'link': video_link,
                    'created_at': timestamp
                }
                requests.post(FIREBASE_DB_URL, json=video_data)
                
                share_link = f"{NETLIFY_SITE_URL}/?v={timestamp}"
                await client.send_message(
                    'me', 
                    f"✅ **নতুন ভিডিও লাইভ হয়েছে!**\n🔗 **শেয়ার লিংক:** {share_link}"
                )
                print(f"✅ ভিডিও লাইভ হয়েছে: {share_link}")
            else:
                print("❌ এরর: @Flezen_Auto_Bot ওপেন করে একবার /start দিন!", res)
        finally:
            if os.path.exists(local_img):
                os.remove(local_img)

print("🚀 Railway 24/7 অটোমেশন চালু হয়েছে (No-Title Mode)...")
client.start()
client.run_until_disconnected()
