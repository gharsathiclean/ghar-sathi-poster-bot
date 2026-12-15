"""Send the poster + caption to your own Telegram chat (free), so you can forward it to
WhatsApp status/group in a few taps. Secrets: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID."""
import json
import os

import requests

meta = json.load(open("out/meta.json", encoding="utf-8"))
caption = open("out/caption.txt", encoding="utf-8").read()[:1000]
token, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
with open(meta["file"], "rb") as f:
    r = requests.post(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data={"chat_id": chat, "caption": caption},
        files={"photo": f},
        timeout=60,
    )
r.raise_for_status()
print("sent to Telegram")
