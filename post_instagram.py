"""Publish today's poster as an Instagram Story via the official Instagram Graph API (free).

Needs a public image URL, so the workflow commits the PNG first and we use raw.githubusercontent.com
(the repo must be public) unless IMAGE_BASE_URL is set (e.g. your GitHub Pages / Netlify URL).

Secrets: IG_USER_ID (Instagram business account id), IG_ACCESS_TOKEN
"""
import json
import os
import sys
import time

import requests

GRAPH = "https://graph.facebook.com/v21.0"


def fail(msg, resp=None):
    print("ERROR:", msg, resp.text if resp is not None else "")
    sys.exit(1)


def wait_for_url(url, tries=8):
    for i in range(tries):
        try:
            if requests.head(url, timeout=15, allow_redirects=True).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(5)
    fail(f"image URL not reachable (is the repo public?): {url}")


def main():
    meta = json.load(open("out/meta.json", encoding="utf-8"))
    base = os.getenv("IMAGE_BASE_URL")
    if not base:
        repo = os.environ["GITHUB_REPOSITORY"]
        branch = os.getenv("GITHUB_REF_NAME", "main")
        base = f"https://raw.githubusercontent.com/{repo}/{branch}"
    url = f"{base}/{meta['file']}"
    wait_for_url(url)

    ig, token = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    r = requests.post(f"{GRAPH}/{ig}/media", data={"media_type": "STORIES", "image_url": url, "access_token": token}, timeout=60)
    if not r.ok:
        fail("create container failed", r)
    container = r.json()["id"]

    for _ in range(12):
        s = requests.get(f"{GRAPH}/{container}", params={"fields": "status_code", "access_token": token}, timeout=30).json()
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") == "ERROR":
            fail(f"container error: {s}")
        time.sleep(5)

    r = requests.post(f"{GRAPH}/{ig}/media_publish", data={"creation_id": container, "access_token": token}, timeout=60)
    if not r.ok:
        fail("publish failed", r)
    print("Instagram story published:", r.json())


if __name__ == "__main__":
    main()
