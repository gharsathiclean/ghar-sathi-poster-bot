# Ghar Sathi daily poster bot (free)

Every day at 07:00 IST a GitHub Action picks today's event, renders a 1080x1920 story poster
(Gujarati + Hindi + English, with a product card from your website), commits it, posts it as an
Instagram Story, and sends a copy to your Telegram for one-tap sharing to WhatsApp status/group.

Cost: Rs 0 (GitHub Actions free tier, Instagram Graph API, Telegram Bot API, Google Calendar API free quota).

## What decides the poster
1. `events.json` exact date (`2027-11-01`)  2. `events.json` yearly date (`10-02`)
3. Google Calendar India holidays (only if `GOOGLE_API_KEY` is set; text from `festivals.json`)
4. Weekday greeting ("Happy Wednesday") with a rotating line and product

Add or edit days in `events.json`. Moving festivals (Diwali, Holi, Navratri...) can be added there by exact date,
or picked up automatically through the Calendar API. Check their dates once a year either way.

## Setup (about 30 minutes, once)
1. Create a **public** GitHub repo and push this folder (public lets Instagram fetch the image from raw.githubusercontent.com).
2. Test first: Actions > daily-poster > Run workflow, set `poster_date`, leave `publish` = false, then look in `posters/`.
3. Instagram Story
   - Switch @gharsathiclean to a Professional (Business/Creator) account and link it to a Facebook Page.
   - Create an app at developers.facebook.com (Business type). Because you are the app admin, development mode is enough, no App Review.
   - Permissions: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`.
   - Get a long-lived user token, then request the Page token from `/me/accounts`. A Page token derived from a long-lived user token does not expire.
   - Find the Instagram account id: `GET /{page-id}?fields=instagram_business_account`.
   - Repo secrets: `IG_USER_ID`, `IG_ACCESS_TOKEN`.
4. Telegram: create a bot with @BotFather, send it a message, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` to read your chat id.
   Repo secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
5. Optional: enable the Google Calendar API in Google Cloud, create an API key, add it as `GOOGLE_API_KEY`.

## Customise
- Brand colours: `:root` variables at the top of `template.html`.
- Languages and order: set `POSTER_LANGS` (e.g. `gu,en`) in the workflow env. First language is the big headline.
- Prices and products: `products.json` (prices are typed in, so update them when your prices change).
- Local test: `pip install -r requirements.txt && python -m playwright install chromium && POSTER_DATE=2026-10-02 python generate_poster.py`

## WhatsApp
WhatsApp has no free official way to post to Status or a group. This repo sends the poster to Telegram so you can forward it.
Fully automatic posting needs an unofficial library (Baileys) on an always-on machine, which risks the number being banned.

## Product and logo images
- `images/` holds background-removed cutouts of your bottles (made from your photos). Replace a file with a better one using the same name to update it.
- The white floor cleaner cutout is the roughest one (white bottle on a white wall); retake it against a darker plain background if you want it cleaner.
- Logo: `images/logo.png` is your Instagram logo cropped to a circle. Replace the file to change it. Poster colours (black, gold, leaf green) come from the logo and live in the `:root` block of `template.html`.
- Glass cleaner and 5 L cans are not in the rotation yet because there are no photos for them; add an entry in `products.json` when you have one.
