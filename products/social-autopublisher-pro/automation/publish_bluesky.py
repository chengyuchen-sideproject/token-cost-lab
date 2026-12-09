import datetime
import json
import os
import re
import sys
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "automation" / "published_state.json"
QUEUE_FILE = ROOT / "content" / "social" / "social_queue.json"
SITE_URL = "https://tokens.sysadminplaybook.com/creator-100usd/"
GUMROAD_URL = os.getenv("GUMROAD_URL", SITE_URL + "#pricing").strip() or (SITE_URL + "#pricing")


def load_state():
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def truncate_for_bluesky(text: str, limit: int = 300) -> str:
    """Ensure post fits within Bluesky's 300-grapheme limit while preserving any trailing URL."""
    if len(text) <= limit:
        return text
    url_match = re.search(r"https?://[^\s]+$", text.strip())
    if url_match:
        url = url_match.group(0)
        prefix = text[: url_match.start()].rstrip()
        allowed = limit - len(url) - 2  # space for "\n" and "…"
        if allowed > 20:
            return f"{prefix[:allowed].rstrip()}…\n{url}"
    return text[: limit - 1].rstrip() + "…"


def build_link_facets(text: str):
    """Build AT Protocol byte-offset facets so URLs are clickable on Bluesky."""
    facets = []
    for match in re.finditer(r"https?://[^\s]+", text):
        url = match.group(0)
        byte_start = len(text[: match.start()].encode("utf-8"))
        byte_end = byte_start + len(url.encode("utf-8"))
        facets.append(
            {
                "index": {"byteStart": byte_start, "byteEnd": byte_end},
                "features": [{"$type": "app.bsky.richtext.facet#link", "uri": url}],
            }
        )
    return facets


def main():
    handle = os.getenv("BSKY_HANDLE", "").strip().lstrip("@")
    app_password = os.getenv("BSKY_APP_PASSWORD", "").strip()

    if not handle or not app_password:
        print("[Bluesky] BSKY_HANDLE or BSKY_APP_PASSWORD not set. Skipping.")
        return

    state = load_state()
    published = set(state.get("bluesky", []))
    queue = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))

    # Publish English-only posts on Bluesky to match its global developer/indie-hacker audience
    ordered = [q for q in queue if q.get("lang") == "en"]
    if not ordered:
        print("[Bluesky] No English posts found in social_queue.json. Skipping.")
        return

    target = next((item for item in ordered if item["id"] not in published), None)
    if not target:
        print("[Bluesky] Completed full 30-day cycle! Resetting queue for Evergreen loop.")
        state["bluesky"] = []
        published = set()
        target = ordered[0]

    # 1. Create session
    sess_resp = requests.post(
        "https://bsky.social/xrpc/com.atproto.server.createSession",
        json={"identifier": handle, "password": app_password},
        timeout=20,
    )
    if sess_resp.status_code != 200:
        print(f"[Bluesky] Auth failed ({sess_resp.status_code}): {sess_resp.text}")
        return
    sess = sess_resp.json()
    did = sess["did"]
    jwt = sess["accessJwt"]

    # 2. Create post with clickable link facets (safe-truncated to 300 graphemes)
    raw_text = target["text"].replace("{{SITE_URL}}", SITE_URL).replace("{{GUMROAD_URL}}", GUMROAD_URL)
    text = truncate_for_bluesky(raw_text, limit=300)
    if len(text) != len(raw_text):
        print(f"[Bluesky] Truncated {target['id']} from {len(raw_text)} to {len(text)} chars to fit 300 limit.")
    now = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    record = {
        "$type": "app.bsky.feed.post",
        "text": text,
        "createdAt": now,
    }
    facets = build_link_facets(text)
    if facets:
        record["facets"] = facets

    post_resp = requests.post(
        "https://bsky.social/xrpc/com.atproto.repo.createRecord",
        headers={"Authorization": f"Bearer {jwt}", "Content-Type": "application/json"},
        json={"repo": did, "collection": "app.bsky.feed.post", "record": record},
        timeout=20,
    )
    if post_resp.status_code == 200:
        uri = post_resp.json().get("uri", "")
        rkey = uri.split("/")[-1] if uri else ""
        print(f"[Bluesky] Published {target['id']} -> https://bsky.app/profile/{handle}/post/{rkey}")
        state.setdefault("bluesky", []).append(target["id"])
        save_state(state)
    else:
        print(f"[Bluesky] Post failed ({post_resp.status_code}): {post_resp.text}")
        sys.exit(1)


if __name__ == "__main__":
    main()
