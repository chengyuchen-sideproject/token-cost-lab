import json
import os
from pathlib import Path
import requests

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
    user_id = os.getenv("THREADS_USER_ID", "").strip()
    token = os.getenv("THREADS_ACCESS_TOKEN", "").strip()

    if not user_id or not token:
        print("[Threads] THREADS_USER_ID or THREADS_ACCESS_TOKEN not set. Skipping.")
        return

    state = load_state()
    published = set(state.get("threads", []))
    queue = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))

    for item in queue:
        if item["id"] in published:
            continue
        text = item["text"].replace("{{SITE_URL}}", SITE_URL).replace("{{GUMROAD_URL}}", GUMROAD_URL)

        # Step 1: Create media container
        create_resp = requests.post(
            f"https://graph.threads.net/v1.0/{user_id}/threads",
            data={"media_type": "TEXT", "text": text, "access_token": token},
            timeout=30,
        )
        if create_resp.status_code != 200:
            print(f"[Threads] Create container failed: {create_resp.text}")
            return
        creation_id = create_resp.json().get("id")

        # Step 2: Publish container
        pub_resp = requests.post(
            f"https://graph.threads.net/v1.0/{user_id}/threads_publish",
            data={"creation_id": creation_id, "access_token": token},
            timeout=30,
        )
        if pub_resp.status_code == 200:
            print(f"[Threads] Published {item['id']} -> {pub_resp.json().get('id')}")
            state.setdefault("threads", []).append(item["id"])
            save_state(state)
        else:
            print(f"[Threads] Publish failed: {pub_resp.text}")
        return

    print("[Threads] All queued posts already published.")


if __name__ == "__main__":
    main()
