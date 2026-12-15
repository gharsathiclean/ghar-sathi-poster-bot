"""Generate today's Ghar Sathi poster.

Priority for choosing the content:
  1. events.json exact date  (YYYY-MM-DD)
  2. events.json yearly date (MM-DD)
  3. Google Calendar India holidays (only if GOOGLE_API_KEY is set; trilingual text from festivals.json)
  4. Weekday greeting

Env vars (all optional):
  POSTER_DATE    YYYY-MM-DD, for testing a specific day
  POSTER_LANGS   comma list, first = big headline. Default "gu,hi,en"
  GOOGLE_API_KEY free Google Calendar API key
  DRY_RUN        "1" = only print the chosen event, do not render
"""
import asyncio
import base64
import datetime
import html
import json
import os
import urllib.parse
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).parent
OUT = ROOT / "out"
POSTERS = ROOT / "posters"
IST = ZoneInfo("Asia/Kolkata")

SITE = "https://gharsathicleaningsolution.netlify.app"
LOGO = f"{SITE}/ghar_sathi_logo_final.png"
PHONE_DISPLAY = "87800 92838"
PHONE_WA = "918780092838"
INSTAGRAM = "@gharsathiclean"

BRAND_LINE = {"gu": "સ્વચ્છ ઘર, ખુશ પરિવાર", "hi": "साफ घर, खुशहाल परिवार", "en": "Pure clean, every day"}

WEEKDAYS = {
    "gu": ["સોમવાર", "મંગળવાર", "બુધવાર", "ગુરુવાર", "શુક્રવાર", "શનિવાર", "રવિવાર"],
    "hi": ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}
GREETING_WORD = {"gu": "શુભ", "hi": "शुभ", "en": "Happy"}
GREETING_SUBS = [  # rotates daily for non-event days
    {"gu": "સ્વચ્છ ઘર, ખુશ પરિવાર", "hi": "साफ घर, खुशहाल परिवार", "en": "A clean home is a happy home"},
    {"gu": "દરેક ખૂણે ચમક", "hi": "हर कोने में चमक", "en": "Shine in every corner"},
    {"gu": "ઘરની સંભાળ, અમારી જવાબદારી", "hi": "घर की देखभाल, हमारी ज़िम्मेदारी", "en": "Caring for your home, every day"},
    {"gu": "તાજગીભર્યો દિવસ તમારો", "hi": "आपका दिन ताज़गी भरा हो", "en": "Have a fresh and sparkling day"},
]
GREETING_EMOJI = ["☀️", "✨", "🌿", "🫧", "🏡"]


def img_src(path_or_url):
    """Local files become data URIs (the page is rendered from a string, so file paths would not load)."""
    if path_or_url.startswith("http"):
        return path_or_url
    p = ROOT / path_or_url
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def logo_src():
    local = ROOT / "images" / "logo.png"
    return img_src("images/logo.png") if local.exists() else LOGO


def load(name):
    with open(ROOT / name, encoding="utf-8") as f:
        return json.load(f)


def today_ist():
    override = os.getenv("POSTER_DATE")
    if override:
        return datetime.date.fromisoformat(override)
    return datetime.datetime.now(IST).date()


def calendar_event(date, festivals):
    key = os.getenv("GOOGLE_API_KEY")
    if not key:
        return None
    cal = urllib.parse.quote("en.indian#holiday@group.v.calendar.google.com", safe="")
    nxt = date + datetime.timedelta(days=1)
    params = {
        "key": key,
        "timeMin": f"{date}T00:00:00+05:30",
        "timeMax": f"{nxt}T00:00:00+05:30",
        "singleEvents": "true",
        "maxResults": 5,
    }
    try:
        r = requests.get(f"https://www.googleapis.com/calendar/v3/calendars/{cal}/events", params=params, timeout=20)
        r.raise_for_status()
        items = r.json().get("items", [])
    except Exception as exc:  # never fail the daily run because of the calendar
        print("calendar lookup failed:", exc)
        return None
    for item in items:
        name = item.get("summary", "")
        low = name.lower()
        for kw, data in festivals.items():
            if kw.startswith("_"):
                continue
            if kw in low:
                return {"kind": "festival", **data}
        # unknown festival: English-only poster
        return {
            "kind": "festival",
            "emoji": "🎉",
            "title": {"en": f"Happy {name}"},
            "sub": {"en": "Wishing you and your family joy and good health"},
        }
    return None


def weekday_greeting(date):
    wd = date.weekday()
    sub = GREETING_SUBS[date.toordinal() % len(GREETING_SUBS)]
    return {
        "kind": "greeting",
        "emoji": GREETING_EMOJI[date.toordinal() % len(GREETING_EMOJI)],
        "title": {l: f"{GREETING_WORD[l]} {WEEKDAYS[l][wd]}" for l in WEEKDAYS},
        "sub": sub,
    }


def pick_event(date):
    events = load("events.json")
    ev = events.get(date.isoformat()) or events.get(date.strftime("%m-%d"))
    if ev:
        return {"kind": "event", **ev}
    ev = calendar_event(date, load("festivals.json"))
    if ev:
        return ev
    return weekday_greeting(date)


def pick_product(event, date, products):
    pid = event.get("product")
    if pid not in products:
        ids = list(products)
        pid = ids[date.toordinal() % len(ids)]
    return pid, products[pid]


def text(d, lang, fallback="en"):
    return d.get(lang) or d.get(fallback) or next(iter(d.values()), "")


def title_size(s):
    n = len(s)
    if n <= 12:
        return 168
    if n <= 18:
        return 142
    if n <= 26:
        return 118
    return 100


def build_html(event, product, product_id, langs):
    esc = html.escape
    titles = [text(event["title"], l) for l in langs]
    # drop duplicate lines (e.g. unknown festival is English only)
    seen, lines = set(), []
    for t in titles:
        if t and t not in seen:
            seen.add(t)
            lines.append(t)
    while len(lines) < 3:
        lines.append("")

    def line_html(cls, t):
        return f'<div class="{cls}">{esc(t)}</div>' if t else ""

    p_names = [text(product["name"], l) for l in langs]
    tpl = (ROOT / "template.html").read_text(encoding="utf-8")
    values = {
        "LOGO": logo_src(),
        "BRAND_LINE": esc(text(BRAND_LINE, langs[0])),
        "EMOJI": event["emoji"],
        "TITLE_SIZE": str(title_size(lines[0])),
        "TITLE_1": esc(lines[0]),
        "TITLE_2_HTML": line_html("title-2", lines[1]),
        "TITLE_3_HTML": line_html("title-3", lines[2]),
        "SUB": esc(text(event["sub"], langs[0])),
        "PRODUCT_IMG": img_src(product["image"]),
        "PRODUCT_NAME_1": esc(p_names[0]),
        "PRODUCT_NAME_2": esc(p_names[-1] if len(p_names) > 1 else ""),
        "PRODUCT_PRICE": esc(product["price"]),
        "PHONE": PHONE_DISPLAY,
        "INSTAGRAM": INSTAGRAM,
    }
    for k, v in values.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    return tpl


def build_caption(event, product, langs):
    heads = [text(event["title"], l) for l in langs]
    subs = [text(event["sub"], l) for l in langs]
    uniq = lambda xs: list(dict.fromkeys(x for x in xs if x))
    return (
        "\n".join(uniq(heads))
        + "\n"
        + "\n".join(uniq(subs))
        + f"\n\n🧴 {text(product['name'], 'en')} ({product['price']})"
        + f"\n🛒 Order on WhatsApp: https://wa.me/{PHONE_WA}"
        + f"\n🌐 {SITE}"
        + f"\n📸 {INSTAGRAM}\n"
    )


async def render(html_text, path):
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.set_content(html_text, wait_until="networkidle")
        await page.evaluate("document.fonts.ready")
        await page.screenshot(path=str(path), type="png")
        await browser.close()


def main():
    date = today_ist()
    langs = [l.strip() for l in os.getenv("POSTER_LANGS", "gu,hi,en").split(",") if l.strip()]
    event = pick_event(date)
    products = load("products.json")
    pid, product = pick_product(event, date, products)
    print(f"{date} -> {event['kind']}: {text(event['title'], 'en')} | product: {pid}")
    if os.getenv("DRY_RUN") == "1":
        return

    OUT.mkdir(exist_ok=True)
    POSTERS.mkdir(exist_ok=True)
    png = POSTERS / f"{date.isoformat()}.png"
    asyncio.run(render(build_html(event, product, pid, langs), png))
    (OUT / "caption.txt").write_text(build_caption(event, product, langs), encoding="utf-8")
    (OUT / "meta.json").write_text(
        json.dumps({"date": date.isoformat(), "file": str(png.relative_to(ROOT)), "title": text(event["title"], "en")}),
        encoding="utf-8",
    )
    print("saved", png)


if __name__ == "__main__":
    main()
