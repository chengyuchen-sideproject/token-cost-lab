import json
import os
from pathlib import Path
import tweepy

ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / "automation" / "published_state.json"
QUEUE_FILE = ROOT / "content" / "social" / "social_queue.json"
SITE_URL = "https://chengyuchen-sideproject.github.io/creator-100usd/"
GUMROAD_URL = os.getenv("GUMROAD_URL", SITE_URL + "#pricing").strip() or (SITE_URL + "#pricing")


def load_state():
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    api_key = os.getenv("X_API_KEY", "").strip()
    api_secret = os.getenv("X_API_SECRET", "").strip()
    access_token = os.getenv("X_ACCESS_TOKEN", "").strip()
    access_secret = os.getenv("X_ACCESS_SECRET", "").strip()

    if not all([api_key, api_secret, access_token, access_secret]):
        print("[X] X API credentials not fully set. Skipping.")
        return

    state = load_state()
    published = set(state.get("x", []))
    queue = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))

    client = tweepy.Client(
        consumer_key=api_key,
        consumer_secret=api_secret,
        access_token=access_token,
        access_token_secret=access_secret,
    )

    for item in queue:
        if item["id"] in published:
            continue
        text = item["text"].replace("{{SITE_URL}}", SITE_URL).replace("{{GUMROAD_URL}}", GUMROAD_URL)
        resp = client.create_tweet(text=text)
        tweet_id = resp.data.get("id") if resp and resp.data else "unknown"
        print(f"[X] Published {item['id']} -> tweet id {tweet_id}")
        state.setdefault("x", []).append(item["id"])
        save_state(state)
        return

    print("[X] All queued posts already published.")


if __name__ == "__main__":
    main()
